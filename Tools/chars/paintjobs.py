"""Prepares control images (and the camera data needed to bake them back) for everyone, and writes the painting job list.
python paintjobs.py head|body Name..."""
import json; from look import *; from views import *
STYLE = '写实电影特效化妆，美剧丧尸剧照级别的硅胶假体，照片，均匀柔和的平光，无投影，无高光，深灰色纯色背景，超高清皮肤纹理，扫描级细节。'
SKIN = '皮肤灰白发青，干枯紧绷，布满皱纹、毛孔、暗紫色尸斑、青黑色细血管，局部脱皮腐烂，眼窝深陷发黑，浑浊发白的眼珠，张开的嘴里露出发黄发黑的牙齿和黑红色牙龈，嘴唇干裂萎缩，嘴边和下巴沾满干涸的黑红色血迹。'
WHO = dict(Clerk='三十多岁的中国男职员，贴头皮的黑色短发，嘴角一侧被撕裂露出血肉和牙齿，颈侧有血肉模糊的咬伤', Worker='五十多岁的中国男工人，花白寸头，满脸深皱纹和泥灰，颧骨处一块皮肉脱落', Auntie='六十岁的中国农村大妈，灰白头发向后梳起贴着头皮，脸颊有溃烂伤口，颈侧被咬开',
    Nurse='年轻中国女护士，黑发向后紧紧梳起贴着头皮，皮肤苍白，喉咙被撕开一个血肉模糊的大伤口', Bare='极度干瘦的中国男人，头发几乎掉光，鼻尖腐烂缺失，皮肤蜡黄发黑开裂像干尸', Father='四十岁的中国男警察，黑色寸头，方脸，面容还比较完整，皮肤灰白，神情哀伤茫然，嘴边只有少量血迹，颈侧一处咬伤', Butcher='肥胖的中国中年男人，油腻的黑色短发，浮肿发青的胖脸，脸颊一块皮肉翻开', Girl='二十岁出头的中国年轻女人，黑发向后贴着头皮，皮肤惨白发青，嘴角到脸颊被撕开露出牙齿')
WEARS = dict(Clerk='脏污发黄的白色长袖衬衫和深灰西裤，黑皮鞋', Worker='敞开的深蓝色工装外套，里面白色旧背心，藏青色工装裤，黄胶鞋', Auntie='紫红底小碎花短袖衬衫，深色宽松长裤，黑布鞋', Nurse='浅粉色护士服短袖连衣裙，白色长裤，白色护士鞋', Bare='赤裸上身露出肋骨，胸腹有被撕开的伤口露出血肉，破烂的蓝色牛仔裤，赤脚', Father='浅蓝色长袖警用衬衫，胸口有口袋和扣子，藏青色警裤，黑色皮带，黑色作战靴', Butcher='油渍斑斑的白色圆领T恤，胸前大片血迹，灰色长裤，黑色雨靴', Girl='砖红色旧连帽卫衣，胸前口袋，浅蓝牛仔裤，白色帆布鞋')
ALT = dict(Clerk='灰蓝色格子长袖衬衫和卡其色长裤，棕皮鞋', Worker='敞开的橙色反光条环卫马甲外套，里面灰色背心，灰色工装裤，黑胶鞋', Auntie='墨绿底大花短袖衬衫，深灰色宽松长裤，黑布鞋', Nurse='白色医生短袖长袍，浅蓝色长裤，白鞋', Butcher='深绿色圆领T恤，胸前大片血迹，黑色长裤，黑色雨靴', Girl='黑色旧连帽卫衣，胸前口袋，灰色牛仔裤，黑色帆布鞋', Bare='赤裸上身露出肋骨，胸腹有被撕开的伤口露出血肉，破烂的黑色长裤，赤脚')
HC = dict(cell=(768, 1024), scale=3050, c=(0, -.015, 1.700)); BC = dict(cell=(896, 1600), scale=838, c=(0, 0, .925)); BODY = [dict(yaw=0), dict(yaw=180)]
def boost(D, s=22, k=2.6, a=.62, b=35):
    d = D.astype('f4'); m = d > 0; bl = cv2.GaussianBlur(d, (0, 0), s) / np.maximum(cv2.GaussianBlur(m.astype('f4'), (0, 0), s), 1e-3); return np.where(m, np.clip(b + a * d + k * (d - bl), 1, 255), 0).astype('u1')
LIVE = dict(Xiaoman=('九岁的中国小女孩，圆脸，黑色头发扎在帽子里，脸上有些灰尘和泪痕，神情疲惫而警惕，健康肤色', '明黄色连帽儿童雨衣，深蓝色长裤，红色雨靴，雨衣陈旧有泥点'), Soldier=('三十岁的中国男军人，头戴绿色钢盔，脸上戴黑色防护面罩和护目镜', '丛林迷彩作训服，战术背心和弹匣袋，黑色作战靴，衣服有泥污'), Hero=('四十多岁的中国男卡车司机，古铜色皮肤，双手粗糙有老茧和泥垢，健康肤色', '深棕色旧帆布工装夹克，袖口磨损起毛'))
CLEAN = '写实照片，扫描级细节，均匀柔和的平光，无投影，无高光，深灰色纯色背景，超高清。'
def main(kind, names):
    jobs = []; os.makedirs(ROOT + '/Art/paint', exist_ok=True); P = ROOT + '/Art/paint/'
    for n in names:
        s, gs, V, T, C = dressed(n); H = HC if kind == 'head' else BC; D, E, F = canvas(V, T, HEAD if kind == 'head' else BODY, H['cell'], H['scale'], H['c']); D = boost(D) if kind == 'head' else boost(D, 14, 3.2, .6, 40)
        Image.fromarray(np.stack([D] * 3, -1)).save(f'{P}{n}_{kind}_ctl.png'); f = 'F:/UEProjects/ThreeClicks/Art/paint/'; w, h = D.shape[1], D.shape[0]
        if n in LIVE and kind == 'head': jobs.append(dict(prompt=f'三视图人物参考图，同一个人的头部：左边是正面，中间是侧面，右边是另一侧面。{LIVE[n][0]}。皮肤毛孔真实自然。{CLEAN}', out=f'{f}{n}_head.png', w=w, h=h, seed=71, control=f'{f}{n}_head_ctl.png', scale=.85))
        elif n in LIVE: jobs.append(dict(prompt=f'人物设定参考图，同一个人的全身两视图，双臂微微张开站立：左边是正面，右边是背面。{LIVE[n][0]}。穿着{LIVE[n][1]}。布料纹理、缝线、纽扣、褶皱清晰。{CLEAN}', out=f'{f}{n}_bodyA.png', w=w, h=h, seed=72, control=f'{f}{n}_body_ctl.png', scale=.8))
        elif kind == 'head': jobs.append(dict(prompt=f'三视图人物参考图，同一个丧尸的头部：左边是正面，中间是侧面，右边是另一侧面。{WHO[n]}。{SKIN}{STYLE}', out=f'{f}{n}_head.png', w=w, h=h, seed=40 + len(n), control=f'{f}{n}_head_ctl.png', scale=.85))
        else:
            for tag, cl in (('A', WEARS), ('B', ALT)):
                if n in cl: jobs.append(dict(prompt=f'人物设定参考图，同一个丧尸的全身两视图，双臂微微张开站立：左边是正面，右边是背面。{WHO[n]}。穿着{cl[n]}。衣服陈旧肮脏，布料纹理、缝线、纽扣、褶皱清晰，沾满泥污和大片干涸的黑红色血迹，多处撕破。双手皮肤灰白发青，指甲发黑。{STYLE}', out=f'{f}{n}_body{tag}.png', w=w, h=h, seed=60 + len(n), control=f'{f}{n}_body_ctl.png', scale=.8))
        print(n, w, h, flush=True)
    json.dump(jobs, open(f'{P}jobs_{kind}_{names[0]}.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
if __name__ == '__main__': main(sys.argv[1], sys.argv[2:])
