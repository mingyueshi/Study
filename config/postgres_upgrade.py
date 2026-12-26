"""Merge rows added by a baseline release into an existing PostgreSQL deployment."""
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

from django.core.management.color import no_style
from django.db import connection, transaction
from django.db.migrations.executor import MigrationExecutor
from config import wiktionary_upgrade as wiki
from config.base_data import BaselineError, encoded, package_rows, read_manifest, sha_file
from config.postgres_baseline import normalized, pg_value, value_type

CHUNK = 1000


@dataclass
class Listed:
    """Rows of one table whose primary keys were registered as added by a release."""
    name: str
    model: object
    fields: list  # Historical fields in package column order.
    key: int  # Position of the primary key in fields.
    rows: dict  # normalized primary key -> (COPY values, canonical bytes).


def stored(listed, cursor, message, *, allow_previous=False):
    """Primary keys found in the database; every stored row must equal the published row."""
    from psycopg import sql
    select = sql.SQL(',').join(
        sql.SQL('{}::text').format(sql.Identifier(field.column)) if value_type(field) == 'JSONField'
        else sql.Identifier(field.column) for field in listed.fields)
    keys = list(listed.rows)
    found = set()
    for start in range(0, len(keys), CHUNK):
        cursor.execute(
            sql.SQL('SELECT {} FROM {} WHERE {} = ANY(%s)').format(
                select, sql.Identifier(listed.name), sql.Identifier(listed.fields[listed.key].column)),
            [[pg_value(listed.fields[listed.key], key) for key in keys[start:start + CHUNK]]])
        for row in cursor.fetchall():
            key = normalized(listed.fields[listed.key], row[listed.key])
            values = [normalized(field, value) for field, value in zip(listed.fields, row)]
            if allow_previous and listed.name == wiki.SOURCE:
                values = wiki.corrected_source([field.column for field in listed.fields], values) or values
            if encoded(values) != listed.rows[key][1]:
                raise BaselineError(message + listed.name + ' ' + str(key))
            found.add(key)
    return found


def missing(listed, found):
    return [key for key in listed.rows if key not in found]


def check_release_evidence(cursor, previous, expected):
    """Local additions must neither disappear with v1 nor become active with v2."""
    records = previous['lexicon_sourcerecord'] | expected['lexicon_sourcerecord']
    forms = previous['lexicon_entryform'] | expected['lexicon_entryform']
    cursor.execute(
        'SELECT r.id, f.id FROM lexicon_sourcerecord r '
        'LEFT JOIN lexicon_entryform f ON f.record_id = r.id WHERE r.release_id IN (%s, %s)',
        [UUID(wiki.PREVIOUS), UUID(wiki.CORRECTED)])
    for record, form in cursor:
        if record.hex not in records or (form and form.hex not in forms):
            raise BaselineError(wiki.CONFLICT + '额外来源记录或词形：' + str(form or record))


def upgrade_postgres_package(root, expected, *, apply, output, previous=None):
    """Merge listed additions, plus the registered internal release switch if required."""
    from psycopg import sql
    manifest = read_manifest(root)
    previous = previous or {}
    unknown = sorted((set(expected) | set(previous)) - {table['name'] for table in manifest['tables']})
    if unknown:
        raise BaselineError('新增数据清单的表不在基础包中：' + unknown[0])
    executor = MigrationExecutor(connection)
    required = {tuple(item) for item in manifest['required_migrations']}
    # The preflight runs before migrate(): map columns through the package's own models.
    historical = executor.loader.project_state(nodes=list(required)).apps
    models = {model._meta.db_table: model for model in historical.get_models()}
    plan, protected = [], []
    with connection.cursor() as cursor:
        for table in manifest['tables']:
            name = table['name']
            if name not in expected and name not in previous:
                continue
            for part in table['files']:
                if sha_file(Path(root) / part['path']) != part['sha256']:
                    raise BaselineError('基础包分片摘要不符：' + part['path'])
            if name not in models:
                raise BaselineError('基础包表没有对应的模型：' + name)
            cursor.execute('SELECT to_regclass(%s)', [name])
            if cursor.fetchone()[0] is None:
                raise BaselineError('数据库缺少基础表，请先完成迁移：' + name)
            fields = {field.column: field for field in models[name]._meta.local_fields}
            names = [column[0] for column in table['columns']]
            if not set(names) <= set(fields):
                raise BaselineError('基础包列与历史模型不匹配：' + name)
            selected = [fields[column] for column in names]
            index = next(i for i, column in enumerate(table['columns']) if column[3])
            requested, existing = expected.get(name, ()), previous.get(name, ())
            rows, original = {}, {}
            for row in package_rows(root, table):
                if row[index] in requested or row[index] in existing:
                    values = [normalized(field, value) for field, value in zip(selected, row)]
                    if row[index] in existing:
                        original[values[index]] = (None, encoded(values))
                    if row[index] in requested:
                        rows[values[index]] = (
                            [pg_value(field, value) for field, value in zip(selected, row)], encoded(values))
            if len(rows) != len(requested) or len(original) != len(existing):
                raise BaselineError('新增数据清单的主键不在基础包中：' + name)
            if original:
                protected.append(Listed(name, models[name], selected, index, original))
            if rows:
                plan.append(Listed(name, models[name], selected, index, rows))
    total = sum(len(listed.rows) for listed in plan)

    def summary(found):
        present = sum(map(len, found.values()))
        return {'tables': len(plan), 'inserted': total - present, 'present': present}

    def inspect_site(cursor):
        for listed in protected:
            found = stored(listed, cursor, wiki.CONFLICT, allow_previous=True)
            if len(found) != len(listed.rows):
                raise BaselineError(wiki.CONFLICT + listed.name)
        if protected:
            check_release_evidence(cursor, previous, expected)
        return {listed.name: stored(listed, cursor, '主键已被占用：') for listed in plan}

    if not apply:
        with connection.cursor() as cursor:
            found = inspect_site(cursor)
        for listed in plan:
            output(f'{listed.name}：待新增 {len(missing(listed, found[listed.name]))} 行，已存在 {len(found[listed.name])} 行。')
        return summary(found)

    with transaction.atomic():
        with connection.cursor() as cursor:
            # Lock before checking v1 and planning v2. Missing rows have no row lock.
            tables = sorted({listed.name for listed in plan + protected})
            if tables:
                cursor.execute(sql.SQL('LOCK TABLE {} IN SHARE ROW EXCLUSIVE MODE').format(
                    sql.SQL(', ').join(map(sql.Identifier, tables))))
            cursor.execute('SET CONSTRAINTS ALL DEFERRED')
            found = inspect_site(cursor)
            locked = [listed for listed in plan if missing(listed, found[listed.name])]
            written = []
            for listed in plan:
                waiting = missing(listed, found[listed.name])
                if waiting:
                    # COPY runs on the driver's cursor and raises the driver's own exception classes;
                    # the wrapper turns them into Django's, so a site row that collides on a unique key
                    # is reported like any other failed check and rolls the transaction back.
                    with connection.wrap_database_errors, cursor.copy(sql.SQL('COPY {} ({}) FROM STDIN').format(
                            sql.Identifier(listed.name),
                            sql.SQL(',').join(sql.Identifier(field.column) for field in listed.fields))) as copy:
                        for key in waiting:
                            copy.write_row(listed.rows[key][0])
                written.append(f'{listed.name}：新增 {len(waiting)} 行，已存在 {len(found[listed.name])} 行。')
            for listed in locked:
                after = stored(listed, cursor, '写入后核对失败：')
                if len(after) != len(listed.rows):
                    raise BaselineError('写入后核对失败：' + listed.name)
            if protected:
                # An interrupted deployment may already have committed this transaction.
                cursor.execute('UPDATE lexicon_lexiconsource SET active_release_id=%s '
                               'WHERE id=%s AND active_release_id=%s AND enabled AND NOT public_allowed',
                               [UUID(wiki.CORRECTED), wiki.SOURCE_ID, UUID(wiki.PREVIOUS)])
                source = next(table for table in protected if table.name == wiki.SOURCE)
                if stored(source, cursor, wiki.CONFLICT) != {wiki.SOURCE_ID}:
                    raise BaselineError(wiki.CONFLICT)
            cursor.execute('SET CONSTRAINTS ALL IMMEDIATE')
            for statement in connection.ops.sequence_reset_sql(no_style(), [listed.model for listed in locked]):
                cursor.execute(statement)
            final = {listed.name: stored(listed, cursor, '主键已被占用：') for listed in plan}
            if summary(final)['inserted']:
                raise BaselineError('基础数据补齐后核对失败，整批回滚。')
    # Report only after the commit: a rolled-back merge must not leave “added” lines in the log.
    for line in written:
        output(line)
    return summary(found)
