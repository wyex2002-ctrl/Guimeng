"""Verify the native difficulty handlers and ground coin renderer."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v467 import BASE, BASE_SHA, DIFFICULTY_LABEL, HERE, OUTPUT
from resource_tools import decode


DIFFICULTY = """
local function load(name, env)
    local fn = assert(loadfile(name .. '.ljbc'))
    setfenv(fn, env)
    return fn
end
local function unreachable() error('Unexpected difficulty setting or control access') end
for _, story in ipairs({'来世续缘', '前尘忆梦'}) do
    local U = {
        ['粑粑麻麻'] = function() end,
        ['窗口相关'] = {人物窗口 = function() end},
        ['背景音乐'] = {播放 = function() end},
    }
    local G = {鼠标指针动画 = function() end}
    local E = setmetatable({Ux雌 = U, Gly独 = G, 启动图片 = {}, 版本号标签 = {},
        ['来世续缘'] = {}, ['前尘忆梦'] = {}, 动画框4 = {播放 = function() end},
        登录按钮 = {}, 登录按钮2 = {}, 选择框6 = {},
        读配置项 = unreachable, 写配置项 = unreachable},
        {__index = _G})
    local menu = load('difficulty', E)
    U.建行卡包 = menu
    menu()
    assert(U.__gm_difficulty_v175 == 2 and E.选择框6.选中 and G.窗口标题:find('困难', 1, true))
    for _, label in ipairs({'简单', '普通', '困难'}) do
        E.选择框6.选中 = false
        menu(story, label, '难度选择')
        assert(U.__gm_difficulty_v175 == 2 and E.选择框6.选中 and G.窗口标题:find('困难', 1, true))
    end
    load('initialize', E)(0)
    assert(U.__gm_difficulty_v175 == 2)
    for _, getter in ipairs({'settings130', 'settings135'}) do
        local config = {游戏难度 = 0, other = true}
        local get = load(getter, E)
        debug.setupvalue(get, 1, {配置 = config})
        assert(get() == config and config.游戏难度 == 2 and config.other)
    end
end
print('PASS startup, restore and former selections are Hard')
"""

GROUND = """
local ground = groundEnv()
for _, item in ipairs({
    {名称 = '金币', 显示名 = '金币', 分类 = '特殊', 子类 = '', 颜色值 = -1},
    {名称 = '金币_大', 显示名 = '金币', 分类 = '特殊', 子类 = '', 颜色值 = -1},
    {名称 = '金币卷', 显示名 = '金币卷', 分类 = '道具', 子类 = '消耗品', 颜色值 = -1},
    {名称 = '太阳水', 显示名 = '太阳水', 分类 = '道具', 子类 = '消耗品', 颜色值 = -1},
}) do
    for _, count in ipairs({1, 257}) do
        for _, outline in ipairs({false, true}) do
            local _, before = ground('previous', item, count, outline)
            local object, after = ground('new', item, count, outline)
            local expected = item.分类 == '特殊' and item.显示名 or before[1]
            assert(after[1] == expected and object.显示内容 == expected and object.数量 == count)
            for i = 2, 5 do assert(after[i] == before[i]) end
        end
    end
end
print('PASS native coin labels hide quantities and retain the pickup amount')
"""


def verify(resource, runtime, report):
    original, data = BASE.read_bytes(), resource.read_bytes()
    assert sha256(original).hexdigest() == BASE_SHA and original[-10:] == data[-10:]
    before, old = decode(original, (76,))
    after, new = decode(data, (12, 76))
    assert [i for i in range(before.protos[0].nkgc)
            if before.protos[0].gc(i) != after.protos[0].gc(i)] == [12, 14, 76]
    screen = new[12].protos[22232]
    assert screen.gc(screen.bc[42678] >> 16).decode('gbk') == DIFFICULTY_LABEL
    assert screen.bc[42734] == jump(42734, 42874, 96)
    assert screen.bc[42879] == ad('KSHORT', 87, 567)
    assert [n for n, (a, b) in enumerate(zip(old[76].protos, new[76].protos, strict=True))
            if a.raw != b.raw] == [1]

    fixture = (HERE / 'combat_ui_ground_regression_v287.lua').read_text(encoding='utf-8')
    fixture = fixture.split('local function groundEnv()', 1)[1].split('local ground = groundEnv()', 1)[0]
    fixture = ('local noop = function() end\nlocal function groundEnv()' + fixture).replace(
        "N.Sys = load('public_sys', N)({get = function(key)",
        "N.Sys = {get = function(key)").replace('    end})\n    local old', '    end}\n    local old')
    with TemporaryDirectory(prefix='guimeng-v467-') as folder:
        work = Path(folder)
        for module, cases in (
            (new[12], {76: 'difficulty', 18564: 'initialize', 130: 'settings130', 135: 'settings135'}),
            (new[76], {1: 'ground_new'}),
            (old[76], {1: 'ground_previous'}),
        ):
            subtrees = trees(module)
            for index, name in cases.items():
                (work / (name + '.ljbc')).write_bytes(standalone(module, subtrees, index))
        (work / 'verify.lua').write_bytes((DIFFICULTY + fixture + GROUND).encode('gbk'))
        result = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=30)
        output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
        print(output)
        assert result.returncode == 0 and output.count('PASS') == 2, output
    report.write_text(json.dumps({
        'version': 'v1.467', 'base': 'v1.466', 'base_sha256': BASE_SHA,
        'sha256': sha256(data).hexdigest(), 'bytes': len(data),
        'windows_x86_luajit_2_0': output.splitlines(), 'all_passed': True,
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v467.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
