"""专项题的复习重点。每题只记一次，依据考查内容给出建议，不推断孩子的主观原因。"""

# 名称与复习建议共用，具体例词和原课链接由对应题目提供。
SKILLS = {
    'y-i': ('词尾 y 变 i', '对比 happy 和 happiness。辅音字母后的 y 常变成 i，接 -ing 时通常保留 y。'),
    'drop-e': ('去掉末尾 e', '读一读 write、writing、writer，比较接 -ing 和 -er 前的拼写。'),
    'double': ('双写末尾辅音', '把 stop 和 stopping 排在一起，圈出加 -ing 前多写的那个 p。'),
    'long-short': ('长短元音辨析', '交替听 fill 和 feel，留意中间元音的长短和音色。'),
    'vowel': ('元音辨析', '先慢读中间的元音，再带上首尾辅音，比较两个词的口形和读音。'),
    'negative': ('否定前缀', '从原词的意思出发，对照 unhappy、impossible、disagree，记住各自的前缀。'),
    'prefix': ('前缀改变词义', '先遮住开头读原词，再把前缀放回去，看看意思怎样变化。'),
    'suffix': ('后缀与词性', '圈出词尾，试试这个词在句子里能表示人、动作还是特点。'),
    'root': ('词根与构词成分', '找出带有核心意思的部分，再读其余词块，最后核对整个词的用法。'),
    'form': ('句子里的词形', '读一遍完整句子，想想空格里要填一个事物、动作、特点，还是做事的方式。'),
    'usage': ('看语境写词', '先从句子里找出谁在做什么。再读空格前后的词，检查填进去的意思和词形是否合适。'),
    'tense': ('动词的变化', '先找句子里表示时间的线索，再看看动词前面有没有其他动词。'),
    'plural': ('名词的复数', '看看句子里有几个，再对照单数形式，检查末尾的字母。'),
    'spelling': ('听读与独立拼写', '先说出单词，再把开头和同组词尾拼起来，最后逐个字母核对。'),
    'letters': ('相同字母的不同读音', '找到相同的字母，分别听它们在两个词里怎么读。'),
    'ending': ('词尾的读音', '从元音开始读到词尾。相同的字母组合有时会读出不同的音。'),
    'odd-letters': ('比较词尾字母', '从右往左逐个比较字母，留心读音相同而写法不同的词尾。'),
    'rhyme': ('韵脚辨析', '从元音听到词尾，试着把押韵的三个词连着读。'),
    'silent': ('不发音的字母', '一边指着字母一边听，找出写出来却没有单独读出来的部分。'),
    'final-e': ('词尾不发音的 e', '读一读 cap 和 cape，看看加上 e 后前面的元音怎样变。'),
    'homophone': ('同音词的语境', '两个词听起来一样时，先读完整句话，再按上下文选择词义。'),
    'picture': ('看图拼复合词', '说出图里的事物，再试着把两块按顺序读出来，听听连起来是什么词。'),
    'split': ('复合词的分界', '从左边找一个认识的单词，再看右边剩下的字母能不能独立成词。'),
    'context': ('复合词的用法', '找出句子里表示地点、动作或用途的线索，再把整个词的意思放进去试一试。'),
}

# 只有含这些拼写现象的具体例词才归入对应组。不能只看一个单词像不像以某个前缀开头。
WORD_SKILLS = {
    'y-i': {'happiness', 'unhappily', 'sunniest', 'cloudier', 'rainier', 'stormiest'},
    'drop-e': {'writer', 'skater', 'baker', 'dancer', 'creative', 'creation', 'reusable',
               'recyclable', 'guidance', 'storage', 'activity'},
    'double': {'runner', 'running', 'runners', 'swimmers', 'sunny'},
    'negative': {'invisible', 'inaudible', 'disagree', 'nonverbal', 'unbelievable', 'unanswered',
                 'unexplored', 'disorganised', 'unpainted', 'unchanged', 'unfinished', 'distrusted', 'disagreement'},
    'plural': {'snowflakes', 'walkways', 'lighthouses', 'cleaners', 'researchers', 'designers',
               'servings', 'improvements'},
    'tense': {'misspelled', 'rebuilt', 'spoken', 'undercooked', 'rewrite', 'guessed', 'restarted', 'trying'},
}

# 新语境考查的用法只作用于该道综合题。同一个词在构词或辨析中可能另有重点。
APPLICATION_SKILLS = {
    'negative': {'unkind', 'impolite', 'unreadable', 'unwashed', 'unknown', 'unplanned', 'discomfort',
                 'disliked', 'unpredictable', 'untested'},
    'plural': {'dancers', 'workers', 'buildings', 'snowballs', 'observations', 'achievements'},
    'tense': {'skated', 'walked', 'cleaned', 'repacked', 'raining', 'replanted',
              'believed', 'agreeing', 'miscounted', 'answered', 'cheered', 'rediscovered',
              'experimenting', 'researched', 'repainted', 'led', 'succeeded', 'starting', 'finishes', 'retrying'},
    'prefix': {'overcooked', 'relearn', 'misspelling', 'replay', 'regrow', 'recheck', 'miscommunication', 'redesign', 'reprint'},
    'suffix': {'trainee', 'developer', 'organiser', 'employer'},
}


def skill_for(question, row, pair_kinds, relatives):
    kind, word = question['kind'], question['word']
    if kind == 'spell':
        return 'spelling'
    if kind == 'odd':
        return 'odd-letters' if row['rule'] == 'letters' else 'rhyme'
    if kind in ('homophone', 'listen'):
        if row['pair'] in ('ship-sheep', 'sit-seat', 'fill-feel', 'full-fool', 'pull-pool'):
            return 'long-short'
        return pair_kinds[row['pair']]
    if kind == 'apply':
        for skill, examples in APPLICATION_SKILLS.items():
            if word in examples:
                return skill
    for skill, examples in WORD_SKILLS.items():
        if word in examples:
            return skill
    if kind in ('build', 'meaning'):
        return row['entry'].split('-')[0]
    parent = relatives[word][1]['parent']
    if parent.endswith('y') and word.startswith(parent[:-1] + 'i') and not word.startswith(parent):
        return 'y-i'
    if (parent.endswith('e') and not word.startswith(parent) and word.startswith(parent[:-1])
            and not word.endswith('ly')):
        return 'drop-e'
    if parent and word in (parent + parent[-1] + ending for ending in ('ing', 'ed', 'er', 'est')):
        return 'double'
    return 'form'
