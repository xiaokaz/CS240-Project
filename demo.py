"""Offline visual comparison, using the same index as benchmark.py."""
import tkinter as tk
from tkinter import ttk
import numpy as np
from rabitq import Index, digits, exact, top, rerank

navy, teal, gray, orange = '#112941', '#087966', '#4c6276', '#b94614'
white, bg = '#ffffff', '#eff4f8'
font = 'Microsoft YaHei UI'


def main():
    x, queries = digits()
    ix = Index.build(x, 32, seed=8)
    root = tk.Tk()
    root.title('RaBitQ    /    手写数字近邻检索')
    root.configure(bg=bg)
    root.tk.call('tk', 'scaling', 1.33)
    root.resizable(False, False)
    fields = tk.Frame(root, bg=white)
    fields.pack(fill='x')
    def label(t, color=gray):
        tk.Label(fields, text=t, font=(font, 10), fg=color, bg=white).pack(
            side='left', padx=(12, 4), pady=13)
    label('查询编号', navy)
    query = tk.StringVar(value='203')
    control = ttk.Spinbox(fields, from_=0, to=len(queries)-1, width=6, textvariable=query,
                          command=lambda: draw())
    control.pack(side='left')
    def select(title, values, default, width):
        label(title)
        box = ttk.Combobox(fields, values=values, width=width, state='readonly')
        box.current(default)
        box.pack(side='left')
        box.bind('<<ComboboxSelected>>', lambda _: draw())
        return box
    probes = select('探测簇数', [1, 2, 4, 8, 16, 32], 2, 4)
    mode = select('重排方式', ['固定候选数', '一次筛选', '分块筛选'], 0, 11)
    budget = select('候选数', [10, 20, 50, 100, 200], 2, 5)
    eps = select('误差系数', [1, 1.9, 3], 1, 4)
    ttk.Button(fields, text='检索', command=lambda: draw(), width=6).pack(side='left', padx=8)
    ttk.Button(fields, text='随机一张', command=lambda: randomize(), width=9).pack(side='left')
    cv = tk.Canvas(root, width=960, height=514, bg=bg, highlightthickness=0)
    cv.pack()
    def text(x, y, t, size=11, color=navy, bold=False, anchor='w'):
        cv.create_text(x, y, text=t, font=(font, -size, 'bold' if bold else 'normal'),
                       anchor=anchor, fill=color)
    def rect(a, b, w, h, color):
        cv.create_rectangle(a, b, a+w, b+h, fill=color, outline='')
    def tile(x0, y0, vec, step):
        for n, v in enumerate(vec):
            value = int(18 + 233*v/16)
            rect(x0+n%8*step, y0+n//8*step, step, step, '#%02x%02x%02x' % ((value,)*3))
    def randomize():
        query.set(str(np.random.default_rng().integers(len(queries))))
        draw()
    def draw(*_):
        cv.delete('all')
        fixed = mode.current() == 0
        budget.configure(state='readonly' if fixed else 'disabled')
        eps.configure(state='disabled' if fixed else 'readonly')
        try:
            i = int(query.get())
            if not 0 <= i < len(queries):
                raise ValueError()
        except ValueError:
            text(32, 62, '请填写 0 到 1796 之间的整数并按回车。', 16, orange)
            return
        q = queries[i]
        truth = top(exact(x, q), 10)
        correct = set(truth)
        ids, scores, lower = ix.scan(q, int(probes.get()),
                                     epsilon=None if fixed else float(eps.get()))
        if len(ids) < 10:
            text(32, 62, '当前簇内不足 10 个样本，请增加探测簇数。', 16)
            return
        rough, _ = rerank(x, q, ids, scores, 10)
        result, reads = rerank(x, q, ids, scores, 10, int(budget.get()), lower,
                               64 if mode.current() == 2 else None)
        covered = len(correct.intersection(ids))
        rect(0, 0, 960, 106, navy)
        tile(22, 13, q, 10)
        text(122, 34, 'RaBitQ   /   图像检索', 21, white, True)
        text(122, 70, f'查询 #{i}     3,823 张底图    64 维', 13, '#bbcfdf')
        for j, (name, value) in enumerate([
                ('扫描二进制码', len(ids)), ('簇内真近邻', f'{covered} / 10'),
                ('重排读取原图', reads), ('重排后召回', f'{len(correct.intersection(result))*10}%')]):
            a = 410+j*135
            text(a, 33, name, 14, '#bbcfdf')
            text(a, 68, str(value), 24, '#74e7c6' if j==3 else white, True)
        for j, (name, found) in enumerate([('精确检索', truth), ('仅用二进制码', rough),
                                           ('原向量重排', result)]):
            y = 119+111*j
            rect(14, y, 932, 103, white)
            text(32, y+34, name, 16, navy, True)
            text(32, y+65, '真实 Top 10' if j==0 else
                 f'命中 {len(correct.intersection(found))} / 10', 14, gray if j==0 else teal)
            for col, idx in enumerate(found):
                a = 154 + col*79
                color = gray if j==0 else (teal if idx in correct else orange)
                tile(a, y+9, x[idx], 8)
                rect(a, y+73, 64, 3, color)
                text(a+32, y+89, f'#{idx}', 13, color, True, 'center')
        text(23, 469, '绿色编号为命中，橙色为未命中。按样本编号判定，数字相同也可能未命中。', 14)
        text(23, 494, '试一试    查询 203，固定候选数 50。把探测簇数从 4 调到 1，观察有多少真近邻仍在扫描范围内。', 13, gray)
    root.bind('<Return>', draw)
    draw()
    root.mainloop()


if __name__ == '__main__':
    main()
