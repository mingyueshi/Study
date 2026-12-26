"""Merge rows added by a baseline release into an existing PostgreSQL deployment."""
from dataclasses import dataclass
from pathlib import Path

from django.core.management.color import no_style
from django.db import connection, transaction
from django.db.migrations.executor import MigrationExecutor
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


def stored(listed, cursor, message):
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
            if encoded([normalized(field, value) for field, value in zip(listed.fields, row)]) != listed.rows[key][1]:
                raise BaselineError(message + listed.name + ' ' + str(key))
            found.add(key)
    return found


def missing(listed, found):
    return [key for key in listed.rows if key not in found]


def upgrade_postgres_package(root, expected, *, apply, output):
    """Plan first and read-only. Only listed keys are written; nothing else in the database changes."""
    from psycopg import sql
    manifest = read_manifest(root)
    unknown = sorted(set(expected) - {table['name'] for table in manifest['tables']})
    if unknown:
        raise BaselineError('新增数据清单的表不在基础包中：' + unknown[0])
    executor = MigrationExecutor(connection)
    required = {tuple(item) for item in manifest['required_migrations']}
    # The preflight runs before migrate(): map columns through the package's own models.
    historical = executor.loader.project_state(nodes=list(required)).apps
    models = {model._meta.db_table: model for model in historical.get_models()}
    plan = []
    with connection.cursor() as cursor:
        for table in manifest['tables']:
            name = table['name']
            if name not in expected:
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
            key = selected[index]
            rows = {}
            for row in package_rows(root, table):
                if row[index] in expected[name]:
                    values = [normalized(field, value) for field, value in zip(selected, row)]
                    rows[normalized(key, row[index])] = (
                        [pg_value(field, value) for field, value in zip(selected, row)], encoded(values))
            if not {normalized(key, pk) for pk in expected[name]} <= rows.keys():
                raise BaselineError('新增数据清单的主键不在基础包中：' + name)
            plan.append(Listed(name, models[name], selected, index, rows))
    total = sum(len(listed.rows) for listed in plan)

    def summary(found):
        present = sum(map(len, found.values()))
        return {'tables': len(plan), 'inserted': total - present, 'present': present}

    if not apply:
        with connection.cursor() as cursor:
            found = {listed.name: stored(listed, cursor, '主键已被占用：') for listed in plan}
        for listed in plan:
            output(f'{listed.name}：待新增 {len(missing(listed, found[listed.name]))} 行，已存在 {len(found[listed.name])} 行。')
        return summary(found)

    with transaction.atomic():
        with connection.cursor() as cursor:
            found = {listed.name: stored(listed, cursor, '主键已被占用：') for listed in plan}
            # New rows have nothing to lock: take the lock before planning again inside it.
            locked = [listed for listed in plan if missing(listed, found[listed.name])]
            if locked:
                cursor.execute(sql.SQL('LOCK TABLE {} IN SHARE ROW EXCLUSIVE MODE').format(
                    sql.SQL(', ').join(sql.Identifier(listed.name) for listed in locked)))
            cursor.execute('SET CONSTRAINTS ALL DEFERRED')
            found = {listed.name: stored(listed, cursor, '主键已被占用：') for listed in plan}
            pending = [listed.name for listed in plan if missing(listed, found[listed.name])]
            if pending != [listed.name for listed in locked]:
                raise BaselineError('待补齐的数据在加锁前发生变化，请重试。')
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
