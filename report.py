"""Typeset the supplied experiment snapshot with ReportLab and Windows fonts."""
import csv, json
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor, Color

home = Path(__file__).resolve().parent
results = home/'results'
for name, file in [('R','Deng'), ('B','Dengb'), ('M','consola')]:
    fm.registerFont(TTFont(name, 'C:/Windows/Fonts/'+file+'.ttf'))
c = Canvas(str(home/'Report.pdf'), pagesize=(596,842))
c.setTitle('RaBitQ 复现实验 | 一位量化与近邻检索')
c.setAuthor('RaBitQ 课程项目 · AI 辅助工作稿')
ink, teal, orange, slate, wash, pale, white = [
    HexColor(v) for v in ('#102940','#007464','#B34B1E','#455E71','#F0F4F7','#E2F5EE','#FFFFFF')]
def rows(name):
    with (results/name).open(encoding='utf8') as f:
        return list(csv.DictReader(f))
def read(tag):
    return {r['method']:{k:float(v) for k,v in r.items() if k!='method'}
            for r in rows(tag+'_summary.csv')}
d, synth = read('digits'), read('clusters')
def rect(x,y,w,h,col):
    c.setFillColor(col)
    c.rect(x,842-y-h,w,h,stroke=0,fill=1)
def line(x,y,u,v,col=slate,w=.6):
    c.setLineWidth(w)
    c.setStrokeColor(col)
    c.line(x,842-y,u,842-v)
def txt(x,y,s,z=11,col=ink,font='R',align='left'):
    s=str(s)
    width=fm.stringWidth(s,font,z)
    if align=='left' and width+x>560:
        print('wide',round(width+x),s)
    c.setFont(font,z)
    c.setFillColor(col)
    {'left':c.drawString,'right':c.drawRightString,'center':c.drawCentredString}[align](x,842-y,s)
def body(y,*lines):
    for i,s in enumerate(lines):
        txt(40,y+18*i,s,10.7)
def sub(y,s):
    rect(40,y-11,3,13,teal)
    txt(51,y,s,14,ink,'B')
def page(n,kind,title):
    if n>1: c.showPage()
    rect(0,0,596,5,teal)
    txt(40,34,'RaBitQ   /   算法设计与分析',10,teal,'B')
    txt(556,34,kind,10,slate,'M','right')
    txt(40,83,title,24,ink,'B')
    line(40,796,556,796)
    txt(40,816,'2026.12.15     /     课程复现实验     /     AI 辅助工作稿，待小组独立核验',9,slate)
    txt(556,816,f'{n:02d}   /   07',10,teal,'M','right')
def box(y,title,*ls):
    rect(40,y,516,45+17*len(ls),pale)
    txt(54,y+22,title,12,teal,'B')
    for i,s in enumerate(ls): txt(54,y+43+i*17,s,10.3)
def table(y,heads,widths,data,h=24,mark=()):
    for i,row in enumerate([heads]+data):
        at=y+i*h
        rect(40,at,516,h,ink if not i else pale if i in mark else wash if i%2 else white)
        left=40
        for j,(s,w) in enumerate(zip(row,widths)):
            txt(left+8 if not j else left+w-8,at+h*.66,s,9.7,
                white if not i else teal if i in mark else ink,
                'B' if not i or i in mark else 'R','right' if j else 'left')
            left+=w
def pct(a): return f'{100*a:.2f}%'
def tile(x,y,vec,size):
    for n,v in enumerate(vec[:64]):
        g=.08+.88*int(v)/16
        rect(x+size*(n%8),y+size*(n//8),size+.1,size+.1,Color(g,g,g))

page(1,'01    /    RETRIEVAL','用一位量化找回最相似的十张图')
body(111,'给定一张手写数字图，从 3,823 张图中找出平方欧氏距离最小的 10 张。怎样把每维 32 位',
     '的向量编码成 1 位，仍能找回相同的样本？本实验用 RaBitQ 分别测量量化、选簇与重排的影响。')
rect(40,151,516,87,ink)
for j,(a,b) in enumerate([('98.10%','重排后 Recall@10'),('502 / 3,823','平均扫描的向量数'),('50','每次重排读取的原图数')]):
    txt(55+170*j,190,a,22,white,'B')
    txt(55+170*j,216,b,10.2,pale)
txt(40,256,'UCI Optdigits   /   32 个簇，探测 4 个，重排 50 条。300 个不同查询各使用 3 组旋转。',10,slate)
sub(292,'一个可以在演示程序中重现的例子')
ex=json.loads((results/'example.json').read_text())
def digits(ext):
    with (home/'data'/('optdigits.'+ext)).open() as f: return list(csv.reader(f))
db=digits('tra')
tile(40,311,digits('tes')[203],7)
txt(112,329,'查询 #203     /     旋转种子 8',12,ink,'B')
txt(112,349,'下方每行按距离从小到大排列。绿色编号命中精确前十，橙色表示未命中。',10,slate)
for i,(label,key) in enumerate([('精确前十','gold'),('二进制粗排','P4-L0'),('重排前 50 条','P4-L50')]):
    y=387+65*i
    txt(40,y+16,label,10.5,ink,'B')
    txt(40,y+35,['参照','命中 5 张','命中 10 张'][i],9.5,slate)
    for j,idx in enumerate(ex[key]):
        x=126+43.6*j
        tile(x,y,db[idx],4.5)
        txt(x+18,y+48,idx,9,slate if i==0 else teal if idx in ex['gold'] else orange,'M','center')
body(593,'只探测最近的簇，69 个样本里只有 3 个真实近邻。探测 4 个簇后，491 个样本已包含全部',
     '10 个真实近邻，但粗排只命中 5 个。用原向量重算前 50 条距离后，另外 5 个也回到了前十。')
box(638,'为什么要同时看召回率和耗时？',
    '本例特意选来展示两种漏检。全部查询中，4 簇重排 50 条的中位耗时为 0.192 ms，',
    '连续运行精确搜索只需 0.122 ms。计时随调用顺序变化，第 6 页有同簇对照实验。')
txt(40,753,'复现对象    Gao & Long，SIGMOD 2024，论文第 3、4 节。这里只复现算法及检索流程，',10,slate)
txt(40,770,'未复刻论文的大规模数据、底层 SIMD 指令或吞吐量。图像来自 UCI Optdigits，出处见第 7 页。',10,slate)

page(2,'02    /    ALGORITHM','从残差向量到距离估计')
body(114,'设库向量为 x，查询为 q，维数为 D。对每个库向量，选它所属簇的中心 c。记 r 为 x 到 c',
     '的距离，s 为 q 到同一中心的距离。矩阵 P 由高斯矩阵做 QR 分解并校正对角符号得到。')
rect(40,153,516,111,wash)
for j,l in enumerate(['z = transpose(P) (x - c)         t = transpose(P) (q - c)',
                       'b = sign(z) / sqrt(D)           rho = dot(b, z) / r',
                       'dist2_hat(x,q) = r^2 + s^2 - 2 r dot(b,t) / rho']):
    txt(54,177+23*j,l,11,ink,'M')
txt(54,247,'sign(0) 取正。若 r 为零则设 rho 为 1，交叉项为零。查询端 t 保留了长度 s。',10,teal)
sub(297,'伪代码   /   建库、粗排、重排')
code=[
'BUILD(X, C, seed)',
'    centers, labels = KMeansPlusPlusAndLloyd(X, C, 15)',
'    P = HaarOrthogonal(D, seed)',
'    for each (id, x) grouped by label:',
'        c = centers[labels[id]]',
'        z = transpose(P) (x - c)    # store radius and correction',
'        append (id, pack(z >= 0), norm(x - c), rho) to list[c]',
'    return centers, P, lists',
'',
'SEARCH(q, p, k, L)',
'    S = empty list',
'    for c in nearest p centers to q:',
'        t = transpose(P) (q - c)',
'        LUT = signed sums for each 8-coordinate block of t',
'        for each entry in list[c]:',
'            a = sum(LUT[j, code[j]] for all j) / sqrt(D)',
'            append (id, r^2 + norm(q - c)^2 - 2 r a / rho) to S',
'    if L == 0: return smallest k IDs by (estimate, id) in S',
'    A = best min(L, size(S)) entries of S by (estimate, id)',
'    return best k IDs of A by (exact squared distance, id)']
rect(40,315,516,316,ink)
for j,l in enumerate(code): txt(54,336+14.6*j,l,10.4,pale if j not in (0,9) else white,'M')
body(660,'要求扫描量至少为 k，正预算 L 至少为 k。查找表把每 8 个坐标的 256 种符号组合预先求和。',
     '扫描时按压缩字节取表项，不展开整库。若末字节未填满，就在查询末尾补零。')
box(706,'可选实验   /   查询量化',
    '把 t 的最小值和最大值之间分成 15 格，按小数部分的概率向上取整，再还原为浮点数。',
    '这保留了随机舍入的条件期望。这里比较精度，未将查询实现为硬件上的 4 位整数运算。')

page(3,'03    /    ANALYSIS','估计为何无偏，排名为何会错')
sub(120,'固定一个向量对，对随机正交矩阵取期望')
body(146,'先假设 r 与 s 非零。令 u = (x - c) / r，v = (q - c) / s，w = P b。由 b 的符号定义，',
     'rho = <w, u> = ||z||_1 / (r sqrt(D))，因此 1 / sqrt(D) ≤ rho ≤ 1，校正分母严格为正。',
     '把 w 分解为 rho u 与正交分量 h 之和。对任意固定 u 的正交变换 R，RP 与 P 同分布，',
     '且 (RP) 的转置作用于 u 的结果不变。因此 b 和 rho 不变，h 变为 Rh。取沿 u 保持不变、',
     '在垂直空间取反的 R，可知给定 rho 时 h 与 -h 同分布，故 E[h | rho] = 0。'.replace('||z||₁','||z||_1'))
rect(40,240,516,66,wash)
txt(52,262,'E[ <w,v> / rho | rho ] = <u,v> + E[ <h,v> | rho ] / rho = <u,v>',10.5,teal,'M')
txt(52,286,'将等式代回平方距离展开式，得到 E[dist2_hat] = ||x - q||²。若 r 或 s 为零则直接精确。',10)
body(330,'结论针对理想实数运算及独立于旋转的固定向量对。有限精度、固定一次旋转和候选筛选都会',
     '限制它的解释范围。估计值可能为负，强行截为零会改变期望。代码保留原值做排序和误差分析。')
sub(387,'数值观察   /   固定真实内积 0.6')
mc=rows('rotations.csv')
table(404,['维度 D','估计均值','均值标准误','偏差','RMSE','RMSE × 根号 D'],
      [70,80,92,76,72,126],[[r['dim']]+[f'{float(r[k]):.5f}' for k in ('mean','se','bias','rmse','scaled')] for r in mc])
body(549,'每个维度独立生成 1,000 个旋转。取 u 为第一个标准基向量，v 的前两项为 0.6 和 0.8。',
     '样本偏差均小于两倍标准误，最后一列较稳定，与误差按根号 D 的倒数衰减相符。有限次',
     '模拟仅作数值核对。两个距离很接近时，哪怕无偏噪声也会改变它们的先后顺序。')
sub(627,'重排的正确性条件')
body(654,'令 G 是按精确距离和编号排序得到的全库前 k，S 是扫描集合，A 是按估计值选出的候选。',
     '若 G 包含于 A，任何 A 中其余样本都排在 G 之后，因此精确重排恢复 G。更一般地，同一',
     '精确排序规则下，命中数恰好为 |G 与 A 的交集|，且不超过 |G 与 S 的交集|。')
box(715,'实践含义','若覆盖率已经低于目标召回率，应先增加探测簇数。覆盖率足够时才考虑扩大重排预算。')

page(4,'04    /    EXPERIMENT','把选簇、编码和重排分开测量')
sub(120,'实验条件与口径')
body(146,'Windows 11，Ryzen 7 6800H，Python 3.12.10，NumPy 2.5.4。BLAS 和 OpenMP 线程数',
     '设为 1。用 UCI Optdigits 的训练集建库，从 1,797 张测试图中按种子 2026 无放回抽 300 张。',
     '每图 64 维，舍弃分类标签。另生成 8 簇高斯数据，库含 2,000 条，查询 100 条，种子 7。',
     '真实数据建 32 簇，合成数据建 8 簇。聚类种子 19，旋转种子 8、29、71。每组配置预热',
     '5 次，随机调整配置顺序。计时包含选簇、查表、选前十及重排，排除建库、真值与指标计算。')
sub(259,'全库扫描对照   /   固定覆盖率为 100%')
names=['Exact','Sign','Rotate','Global','Local-all','Local-4bit','Global-50']
table(277,['配置','真实召回','合成召回','真实 MAE','P50 (ms)','P95 (ms)'],
      [121,80,80,82,76,77],[[n,pct(d[n]['recall']),pct(synth[n]['recall'])]+
      [f'{d[n][k]:.3f}' for k in ('scan_mae','p50','p95')] for n in names],h=24,mark=(5,))
body(494,'Sign 直接对全局残差取符号，Rotate 再引入旋转，二者均令 rho 为 1。Global 加入校正。',
     'Local-all 改用局部中心，Local-4bit 再量化查询。Global-50 对全局估计前 50 条做精排。',
     'MAE 为粗排平方距离与双精度真值的平均绝对误差。耗时分位数均来自真实图像查询。')
box(560,'为什么旧方案在合成数据上表现差？',
    '全局中心下，同簇点共享很大的偏移，距离展开式中的大项相减，交叉项的误差会影响近邻次序。',
    '固定扫描集合后，局部中心使合成数据的 MAE 从 63.86 降至 23.99，召回提升 39.47 个百分点。',
    '同样的改动在真实数据上提升 16.58 个百分点。这里的证据支持该解释，不能推广到所有分布。')
sub(692,'如何读这些数值')
body(719,'真值按 FP64 直接求差，基线与重排使用 FP32。Recall@10 是与真值相交的编号数除以 10，',
     '再对查询和旋转取均值。它不衡量数字类别是否相同。三次旋转重复使用相同的查询，不能',
     '当作 900 张独立测试图。真实数据全局估计平均每次有 0.082 个负值，未对其截断。')

page(5,'05    /    TRADE-OFFS','多探测几个簇，还是多重排几条？')
body(113,'横轴为候选预算 L，零表示完全不重排。纵轴为真实图像的 Recall@10。为看清低预算区间，',
     '横轴各档等距排列。图例括号内为该设置扫描到的真实近邻比例，即使全部重排也无法超过它。')
for v in [60,70,80,90,100]:
    y=317-(v-60)*3.3
    line(84,y,412,y,HexColor('#CCDBE0'))
    txt(74,y+3,str(v)+'%',9,slate,'R','right')
for j,n in enumerate([0,20,50,100,200]):
    txt(88+j*80,337,str(n),10,slate,'M','center')
for m,(p,col) in enumerate([(8,teal),(4,orange),(1,slate)]):
    prev=None
    for j,n in enumerate([0,20,50,100,200]):
        rec=d[f'P{p}-L{n}']
        x,y=88+j*80,317-(rec['recall']*100-60)*3.3
        if prev: line(*prev,x,y,col,1.6)
        c.setFillColor(col)
        c.circle(x,842-y,2.6,stroke=0,fill=1)
        prev=x,y
    txt(428,174+m*17 if m<2 else 269,f"{p} 簇  ({pct(rec['ceiling'])})",10,col,'B')
body(367,'从 1 簇增加到 4 簇，平均扫描量从 134 条增至 502 条，覆盖率从 75.90% 增至 98.30%。',
     '固定 4 簇，预算从 50 翻倍到 100 仅多召回 0.18 个百分点。若目标超过 99%，探测 8 簇并',
     '重排 50 条可达到 99.42%，但平均扫描 1,018 条，中位耗时升至 0.277 ms。')
sub(440,'改进实验   /   用逐步收紧的阈值减少原向量读取')
body(465,'以估计前十的精确第十名距离为阈值 T。对其余点，用估计值减去下式作为概率下界。',
     '一次筛选读取下界不超过 T 的所有点。分块策略按索引顺序每 64 个幸存点更新一次 T。')
txt(44,511,'margin = 2 r s × epsilon × sqrt( (1 / rho² - 1) / (D - 1) )',11,teal,'B')
ns=['P4-L50','Once-1','Block-1','Once-1.9','Block-1.9','Once-3','Block-3']
table(525,['4 簇配置','召回率','旋转间标准差','平均读取数','P50 (ms)','P95 (ms)'],
      [101,74,96,91,77,77],[[n,pct(d[n]['recall']),pct(d[n]['sd'])]+
      [f'{d[n][k]:.3f}' for k in ('reads','p50','p95')] for n in ns],h=21.5,mark=(1,5))
body(722,'系数 1.9 时，分块使平均读取数减少 10.4%，但 P95 从 0.304 增至 0.337 ms。阈值只会降低，',
     '若所有下界都成立，被跳过的点就不能入围。论文给出的是单对向量的概率界，可能误删近邻。',
     '表中标准差由三个旋转各自的平均召回计算。若优先考虑本机查询延迟，参见第 6 页。')


page(6,'06    /    PAIRED COMPARISON','分簇之后，量化还带来了什么？')
body(113,'比较全库精确搜索与分簇量化检索时，两步同时改变了。为分开它们的作用，补充一个使用',
     '相同中心、相同簇和相同样本编号的基线 IVF-Flat，直接在选中簇中计算精确距离。')
sub(168,'补充实验   /   同一查询内随机调整三种方法的运行顺序')
pairs=rows('paired_summary.csv')
table(187,['检索方法','召回率','读取原向量','P50 (ms)','P95 (ms)'],[152,83,108,86,87],
    [[label,pct(float(a['recall']))]+[f'{float(a[k]):.3f}' for k in ('reads','p50','p95')]
     for label,a in zip(['IVF-Flat，4 簇','RaBitQ，4 簇，L=50','全库精确搜索'],pairs)],h=26,mark=(2,))
body(320,'固定第 4 页的查询样本和随机种子，每种方法先预热 5 次，再按查询逐个比较。IVF-Flat',
     '把原向量按簇连续存放，RaBitQ 按簇存储二进制码，精排时用编号回读原向量。计时均含',
     '前十选择。各配置分别记录 900 次查询，原始数据保存在 paired_queries.csv。')
sub(407,'平均每次读取多少条原向量？')
for j,(name,n,col) in enumerate([('全库精确搜索',3823,slate),('IVF-Flat',502.01,teal),('RaBitQ',50,orange)]):
    y=430+j*32
    txt(40,y+12,name,10.5,ink,'B')
    rect(130,y,365,15,wash)
    rect(130,y,365*n/3823,15,col)
    txt(554,y+12,f'{n:,}',10.5,col,'B','right')
body(542,'相同选簇下，RaBitQ 比 IVF-Flat 少读 90.04% 的原向量，额外损失 0.20 个百分点召回。',
     '这只统计进入精确距离计算的向量条数，不等于物理内存流量。两者都要选簇，RaBitQ',
     '还要读取压缩码和系数。900 次配对中，IVF-Flat 有 897 次更快。')
box(610,'为什么全库精确搜索的两次计时不同？',
    '主实验按配置连续运行，全库搜索中位数为 0.122 ms。补充实验交错调用，为 0.284 ms。',
    '运行顺序、缓存、临时数组和机器负载都有可能影响结果。没有硬件计数器，无法归因。',
    '因此不能只挑更慢的一次基线宣称加速。这个小库中，精确扫描选中簇是更好的延迟基线。')
body(739,'若迁移到更大图库，下一步应固定召回率目标，在相同索引布局下增加数据规模，再测批量',
     '吞吐、尾延迟和常驻内存。当前实验未测量磁盘读写、SIMD 或百万级数据。')

page(7,'07    /    COST & SCOPE','代价、复现范围与小组安排')
sub(119,'时间复杂度')
body(145,'N 为库大小，C 为簇数，I 为迭代轮数，p 为探测簇数，M 为实际扫描量，B 为每码字节数',
     '即 D / 8 向上取整。建库耗时 O(I N C D + D³ + N D² + N log N)，分别来自聚类、QR、',
     '旋转和按簇整理。查询需 O(C D + p D² + 256 × 8 p B + M B)，再加选择和重排。',
     '选前 L 用划分及局部排序，通常 O(M + L log L)，大量并列时按编号排序可达 O(M log M)。',
     '固定重排额外需 O(L D + L log L)。分块若读 R 条、合并 H 次，每块最多 64 条，则另需',
     'O(M + R D + H (k + 64) log(k + 64))。最坏可能读完整个扫描集合。')
sub(275,'空间核算   /   32 簇索引，单位为字节')
table(292,['常驻内容','字节数','相对原向量','用途'],[156,95,95,170],[
    ['FP32 原向量','978,688','100.00%','全库精确搜索'],
    ['仅二进制码','30,584','3.13%','每条 8 字节'],
    ['索引与共享符号表','109,360','11.17%','无需原图的粗排'],
    ['索引、符号表及原向量','1,088,048','111.17%','本地精排与演示']],h=23,mark=(3,))
body(433,'索引含码、半径、校正系数、编号、簇偏移、中心及旋转矩阵，共 101,168 字节。另加 8,192',
     '字节的共享符号表，约压缩 8.95 倍。以上只计数组载荷，未计 Python 对象、查询及临时缓冲。',
     '查询表另占 4 × 256 p B 字节。批量取表可用 O(M B) 暂存，固定重排还需 O(L D) 空间。')
sub(509,'五人分工建议   /   尚未确认实际贡献')
table(527,['角色','独立工作和可检查的产物'],[111,405],[
    ['A    数学推导','复核反射对称证明，换向量夹角独立重做旋转实验'],
    ['B    编码与查表','对照逐维内积检查字节顺序，给出非整字节维度例子'],
    ['C    聚类与检索','改变簇数并固定预算，解释覆盖率和排序损失'],
    ['D    基准与统计','独立复跑并记录环境与分位数，复核内存计数'],
    ['E    改进与演示','对照不同分块大小，展示漏召回案例并汇总限制']],h=21)
txt(40,674,'代码、实验和工作稿由 AI 协助生成。没有复制作者项目代码。请按课程规则记录实际贡献和引用。',10,slate)
txt(40,700,'论文与数据来源',11,ink,'B')
for i,s in enumerate(['J. Gao & C. Long (2024). RaBitQ: Quantizing High-Dimensional Vectors with a Theoretical Error',
    'Bound for Approximate Nearest Neighbor Search. Proc. ACM Manag. Data 2(3), 167. SIGMOD 2024.',
    'doi.org/10.1145/3654970     /     作者公开版 arXiv:2405.12497',
    'E. Alpaydin & C. Kaynak (1998). Optical Recognition of Handwritten Digits. UCI Machine Learning',
    'Repository. doi.org/10.24432/C50P49     /     CC BY 4.0，原始数据未修改，图像按数值重绘。']):
    txt(40,717+i*14,s,9.4,slate)
c.linkURL('https://doi.org/10.1145/3654970',(40,94,161,109),relative=0)
c.linkURL('https://doi.org/10.24432/C50P49',(40,64,300,79),relative=0)
c.save()
