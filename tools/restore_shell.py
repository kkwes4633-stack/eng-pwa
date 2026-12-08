# -*- coding: utf-8 -*-
"""把 eng 的外壳恢复成「英语学习台」那套，并在其上做排版优化。
基准：D:/学习/.ref/index.html.bak-shell-20261206 里的 <style>（旧外壳，含课本模块样式）
目标：D:/学习/eng-pwa/index.html（保留当前 JS 与课本模块）
"""
import io, sys

TARGET = r'D:/学习/eng-pwa/index.html'
OLD    = r'D:/学习/.ref/index.html.bak-shell-20261206'

APPENDIX = r'''
/* ==================== 合并版附录：变量补齐 + 排版优化 ==================== */
/* 1) 旧主题缺少新外壳用到的 10 个变量，这里按旧 token 映射，五套主题自动跟随 */
body[data-theme],:root{
  --brand:var(--pri); --brand-strong:var(--pri-d); --brand-soft:var(--soft);
  --text:var(--ink); --on-brand:#fff; --bg-elev:var(--card); --bg-muted:#EEF3F7;
  --focus:color-mix(in srgb,var(--pri) 50%,transparent);
}
/* 2) 课本区与内容列对齐：不再用负边距出血，改回内容宽度 */
.kb{margin:0;padding:16px 0 36px;min-height:calc(100vh - 190px)}
@media(max-width:520px){.kb{margin:0;padding:14px 0 28px}}
/* 3) 导航左右边距与内容列一致 */
nav .tabs{padding:0 14px}
/* 4) 排版节奏：卡片内首标题不留上边距，卡片之间收成统一间距 */
.card>h2:first-child,.card>h3:first-child,.card>h1:first-child{margin-top:0}
.card+.card,.card+section,.kb+.card{margin-top:12px}
.card>p:last-child,.card>div:last-child{margin-bottom:0}
/* 5) 触控目标与文本对齐 */
.tab{min-height:44px}
.btn,.opt,.inp{box-sizing:border-box}
/* 6) 桌面端收窄阅读宽度，避免长行 */
@media(min-width:900px){
  .wrap{max-width:920px}
  nav .tabs{max-width:920px}
}
/* 7) 窄屏再压一档，防止横向溢出 */
@media(max-width:380px){
  .wrap{padding:0 10px}
  nav .tabs{padding:0 10px}
  .tab{padding:10px 7px;font-size:12.5px}
}
'''

def css_of(s):
    i = s.find('<style>'); j = s.find('</style>')
    assert i > 0 and j > i
    return i + 7, j

def main():
    cur = io.open(TARGET, encoding='utf-8').read()
    old = io.open(OLD, encoding='utf-8').read()
    i, j = css_of(old)
    old_css = old[i:j]

    # 换外壳样式
    a, b = css_of(cur)
    cur = cur[:a] + old_css + APPENDIX + cur[b:]

    # 顶栏结构还原成旧版（旧 CSS 认的是 #appName / #whoLabel 兄弟结构）
    new_brand = ('<span class="brand-copy"><span id="appName" data-act="name-edit" '
                 'title="点一下改名字">全科学习台</span>'
                 '<small class="brand-kicker" id="whoLabel">馨馨</small></span>')
    old_brand = ('<span id="appName" data-act="name-edit" title="点一下改名字">'
                 '全科学习台</span> <small id="whoLabel">馨馨</small>')
    if new_brand in cur:
        cur = cur.replace(new_brand, old_brand)
        print('顶栏结构已还原')
    else:
        print('⚠ 顶栏结构未命中，检查当前标记')

    io.open(TARGET, 'w', encoding='utf-8').write(cur)
    print('样式已替换，新文件长度', len(cur))

if __name__ == '__main__':
    main()
