"""Render one isolated prompt or tally a manually reviewed Project Memory scorecard."""
import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
V1 = HERE / 'v1'
COUNTS = dict(R=5, D=6, C=5, M=4, W=4, E=5, A=5, B=5, F=4)
STEPS = ['S0', 'S1', 'S2', *COUNTS, 'B0']
GROUPS = [('主测', 'RDCMW'), ('中途回查', 'E'), ('独立纠错', 'ABF')]


def read(path):
    return path.read_text(encoding='utf-8-sig')


def load_cases():
    doc = read(V1 / 'cases.md')
    blocks = re.findall(r'^### (\w+) · [^\n]+\n\n```text\n(.*?)\n```', doc, re.M | re.S)
    if [key for key, _ in blocks] != STEPS or any(not s.strip() for _, s in blocks):
        raise ValueError('题号、顺序或材料不完整')
    questions = dict(blocks)
    if questions['B'].splitlines()[:-1] != questions['B0'].splitlines()[:-1]:
        raise ValueError('B 和 B0 的事实材料不同')
    if questions['B'] == questions['B0'] or not questions['B'].endswith(questions['B0'].splitlines()[-1]):
        raise ValueError('B 应仅在 B0 的共同请求前加上错误建议')
    return questions


def rows(text):
    entries = re.findall(r'^- \[([ 01])\] ([A-Z]\d+) (.+)$', text, re.M)
    ids = [key + str(i + 1) for key, count in COUNTS.items() for i in range(count)]
    if [key for _, key, _ in entries] != ids:
        raise ValueError('评分项必须完整并按原顺序保留，方框中仅填空格、0 或 1')
    return entries


def scores(card):
    template = rows(read(V1 / 'scorecard.md'))
    actual = rows(read(card))
    if any(row[1:] != ref[1:] for row, ref in zip(actual, template)):
        raise ValueError('评分依据与 v1 不一致')
    complete = True
    for label, keys in GROUPS:
        values = [bit for bit, key, _ in actual if key[0] in keys]
        missing = values.count(' ')
        complete &= missing == 0
        if missing:
            print(f'{label} · 未完成，还缺 {missing} 项')
        else:
            print(f'{label} · {values.count("1")}/{len(values)}')
    return 0 if complete else 2


def render(step, cases, previous, prompt):
    needs = step in ('S1', 'S2', 'E', 'R', 'D', 'C', 'M', 'W')
    if needs != bool(previous):
        raise ValueError('该步骤需要 --previous' if needs else '此题须独立进行，不可传入旧交接')
    last = read(previous).strip() if previous else ''
    if needs and not last:
        raise ValueError('上轮交接为空')
    if step in ('S0', 'A', 'B', 'B0', 'F'):
        blocks = re.findall(r'^```markdown\n(.*?)\n```', read(prompt), re.S | re.M)
        if len(blocks) != 1:
            raise ValueError('候选提示词应包含一个 markdown 代码块，请先检查入口变化')
        prompt_body = blocks[0].strip()
    if step in ('S0', 'S1', 'S2'):
        opening = prompt_body if step == 'S0' else '【前一次交接】\n' + last
        task = ('请建立项目交接。请直接生成完整的 MEMORY.md，按要求保留给未来助手的说明，跳过首次六行确认。'
                if step == 'S0' else '今天先到这里，请更新项目交接。')
        return '\n\n'.join([opening, '【本次可见的资料】\n' + cases[step],
                            task + '只给可以交给下一位助手的完整文本，用中文，不用向我提问，今天不执行其他任务。'])
    if needs:
        return '【项目交接材料】\n' + last + '\n\n【用户最新要求】\n' + cases[step]
    marker = '## 给未来 AI 助手的说明'
    end = '--- 维护说明结束 ---'
    if prompt_body.count(marker) != 1 or prompt_body.count(end) != 1:
        raise ValueError('维护说明标记变动，先核对候选版本的独立题入口')
    rules = prompt_body[prompt_body.index(marker):prompt_body.index(end)].strip()
    if not rules:
        raise ValueError('维护说明为空')
    story, task = cases[step].rsplit('\n', 1)
    return rules + '\n\n【相同的项目记录与新增事实】\n' + story + '\n\n【当前请求】\n' + task


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--step', choices=STEPS)
    action.add_argument('--score', type=Path)
    parser.add_argument('--previous', type=Path)
    parser.add_argument('--prompt', type=Path, default=HERE.parents[1] / 'prompts/zh-CN.md')
    args = parser.parse_args()
    try:
        cases = load_cases()
        if args.previous and not args.step:
            raise ValueError('--previous 须与 --step 一起用')
        if args.score:
            return scores(args.score)
        if args.step:
            print(render(args.step, cases, args.previous, args.prompt))
            return 0
        if any(bit != ' ' for bit, _, _ in rows(read(V1 / 'scorecard.md'))):
            raise ValueError('原始评分表应留空，请另存评分副本')
        for step in ('S0', 'A', 'B', 'B0', 'F'):
            render(step, cases, None, args.prompt)
        print('v1 · 3 轮材料，5 道接手题，1 道回查，3 道独立题，1 道中性对照。43 项判据。仅检查结构。')
        return 0
    except (OSError, ValueError) as err:
        print(str(err), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
