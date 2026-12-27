"""Lays the whole route out and bakes it for the browser: chunks of merged static geometry, instanced clutter, terrain, road, decals,
lights, doors, items, enemies, triggers, and the walk grid. Writes Art/web/world.json + world.bin"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json, struct, math, subprocess, numpy as np; from land import *; from kit import ROOT
WEB = ROOT + '/Art/web'; MESH = ROOT + '/Art/mesh'; os.makedirs(WEB, exist_ok=True); rng = np.random.default_rng(11)
H = lambda x, y: float(flat(np.array([x], float), np.array([y], float))[0]); Ez = lambda y: float(E(y)); CX = lambda y: float(cx(y))
def tang(y): d = (CX(y + .5) - CX(y - .5)); return math.degrees(math.atan2(1, d))                         # heading along the route
# ---------------------------------------------------------------- material table: slot -> (layer, scale, rgb, rough, metal, emissive, flags)
LAYERS = ['TileWhite', 'Terrazzo', 'ClinicWall', 'Shutter', 'Ceiling', 'Fabric', 'Brick', 'PlasterOut', 'PlasterBrick', 'Concrete', 'ConcreteCrack', 'BrickPaint', 'Goods', 'WoodOld', 'MetalRust', 'Print0', 'Print1', 'Print2', 'Print3', 'Print4', 'Print5', 'Print6', 'Wood', 'Tarp']
LI = {k: i for i, k in enumerate(LAYERS)}
def T_(l, s=.5, c=(1, 1, 1), r=1., m=0., f=0): return (LI[l], s, c, r, m, 0., f)
def C_(c, r=.6, m=0., e=0., f=0): return (255, 1., c, r, m, e, f)
SIGN_ORDER = ['mian', 'yao', 'wujin', 'lifa', 'shouji', 'chaoshi', 'zhaodai', 'yingxiang', 'wangba', 'shouyi', 'jiu', 'shaokao', 'jiayou', 'weisheng', 'paichu', 'guangbo']; POST_ORDER = ['missing1', 'missing2', 'notice1', 'notice2', 'poster1', 'poster2', 'map', 'paper', 'drawing', 'photo', 'calendar', 'xx']
SIGNS = dict(SignMian='mian', SignYao='yao', SignWujin='wujin', SignLifa='lifa', SignShouji='shouji', SignChaoshi='chaoshi', SignZhaodai='zhaodai', SignPhoto='yingxiang', SignWangba='wangba', SignShouyi='shouyi', SignJiu='jiu', SignShaokao='shaokao', SignGas='jiayou', SignClinic='weisheng', SignRadio='guangbo', SignMart='chaoshi')
POST = dict(PaperA='notice1', PaperB='missing1', PhotoP='photo', DrawP='drawing')
M = dict(TileWhite=T_('TileWhite', .42), TileGreen=T_('TileWhite', .42, (.62, .80, .70)), TilePink=T_('TileWhite', .42, (.88, .68, .62)), Terrazzo=T_('Terrazzo', .4, f=1), FloorTile=T_('Terrazzo', .55, (.92, .90, .84), f=1), ClinicWall=T_('ClinicWall', .3125), Shutter=T_('Shutter', 1), Ceiling=T_('Ceiling', .42), Brick=T_('Brick', .5, (.86, .80, .78)), Plaster=T_('PlasterOut', .33, (.92, .90, .84)), PlasterOut=T_('PlasterOut', .33, (.88, .86, .78)), BrickPaint=T_('BrickPaint', .5, (.80, .80, .78)), Concrete=T_('Concrete', .45, (.80, .80, .79)), Roof=T_('ConcreteCrack', .25, (.55, .55, .56), f=1), Asphalt2=T_('ConcreteCrack', .3, (.42, .42, .44), f=1), Stone=T_('Concrete', .8, (.68, .68, .66)), MetalRust=T_('MetalRust', .8, (.8, .8, .8), .9, .5), Galv=C_((.46, .48, .49), .45, .7), MetalDark=C_((.055, .055, .06), .55, .6), MetalPaint=C_((.20, .27, .27), .5, .2), Alu=C_((.50, .51, .52), .38, .8), OldWoodFloor=T_('WoodOld', .4, f=1), WoodDark=T_('Wood', .6, (.42, .34, .28)), WoodGreen=C_((.17, .27, .20), .55), Acoustic=T_('Fabric', 1.2, (1.5, 1.35, 1.1)), Curtain=T_('Fabric', .8, (1.9, 1.4, 1.2)), Canvas=T_('Fabric', .9, (1.1, 1.4, .8)), Tarp=T_('Fabric', .7, (.7, 1.5, 1.1)), TarpStripe=T_('Fabric', .7, (2.6, .7, .6)), ClothA=T_('Fabric', 1.5, (3, 2.4, 2.2)), ClothB=T_('Fabric', 1.5, (1.2, 1.4, 2.4)), Sandbag=T_('Fabric', 1.5, (3.0, 2.6, 1.7)), Sheet=T_('Fabric', 1.2, (4.2, 4.1, 3.6)),
    AcWhite=C_((.55, .55, .51), .5), BlackV=C_((.008, .008, .009), .9), GlassDark=C_((.012, .016, .020), .06, 0, 0, 2), PaintRed=C_((.42, .035, .025), .45), Plastic=C_((.028, .028, .030), .45), Rubber=C_((.022, .022, .022), .85), Pvc=C_((.48, .48, .45), .5), RackGreen=C_((.10, .15, .13), .5, .3), LedGreen=C_((.05, .9, .2), .5, 0, .7, 4), LedRed=C_((1, .05, .02), .5, 0, .9, 4), LampGlass=C_((.95, .92, .82), .4, 0, .0, 8), LcdOrange=C_((1, .42, .08), .4, 0, .16, 4), Mesh=C_((.25, .26, .26), .6, .5, 0, 16), HornGrey=C_((.36, .38, .37), .5, .4), CabBlue=C_((.045, .11, .22), .32, .1, 0, 32), BusPaint=C_((.50, .47, .40), .38, 0, 0, 32), ArmyGreen=C_((.075, .095, .05), .6, .1), TankSteel=C_((.42, .43, .44), .30, .8, 0, 32), CarPaint=C_((1, 1, 1), .28, .15, 0, 64), CarTrim=C_((.018, .018, .019), .6), CarChrome=C_((.60, .61, .62), .18, 1), CarRim=C_((.32, .33, .34), .35, .9), CarTire=C_((.018, .018, .018), .9), CarInterior=C_((.022, .021, .021), .8), Plate=C_((.03, .08, .34), .4), HeadLight=C_((.75, .76, .74), .12, 0, 0, 128), TailLight=C_((.36, .015, .010), .2), SirenRed=C_((1, .04, .02), .3, 0, .0), SirenBlue=C_((.04, .12, 1), .3, 0, .0), BarrelRed=C_((.46, .05, .03), .5, .3, 0, 32), GenYellow=C_((.52, .34, .03), .45, .1, 0, 32), Porcelain=C_((.30, .14, .09), .2), SignBlue=C_((.015, .07, .30), .45), BarrierPaint=C_((.62, .10, .05), .5), ConeOrange=C_((.75, .16, .03), .55), Crate=C_((.22, .30, .42), .55), TrashBag=C_((.014, .014, .016), .30), Cardboard=T_('Wood', 1.2, (.95, .78, .58)), BottleGlass=C_((.03, .10, .04), .06), Lantern=C_((.85, .07, .03), .6, 0, .0, 8), GoldPaint=C_((.60, .38, .10), .4, .6), ScooterPaint=C_((.45, .07, .06), .35, .1, 0, 64), AmmoGreen=C_((.10, .12, .055), .6), AmmoCard=C_((.55, .42, .22), .8), ShellCard=C_((.55, .08, .05), .7), BandageBox=C_((.80, .80, .76), .7), CandyBag=C_((.86, .84, .80), .25), GunBlack=C_((.022, .022, .024), .38, .8), Brass=C_((.62, .42, .16), .3, 1), Clipboard=C_((.20, .13, .08), .7), HairTie=C_((.52, .02, .03), .8), Flat=C_((.5, .5, .5), .8), AxeRed=C_((.40, .025, .018), .38, .15, 0, 32), Polymer=C_((.030, .031, .033), .62), Petrol=C_((.42, .26, .06), .1), Tape=C_((.03, .03, .032), .75), LabelPaper=C_((.60, .52, .36), .8), Gore=C_((.14, .010, .008), .18), SteelEdge=C_((.24, .245, .25), .34, 1), AxeWood=T_('Wood', 1.6, (.95, .72, .48), .8), Bone=C_((.55, .48, .34), .4), Paint=C_((.4, .4, .4), .5))
for i, k in enumerate('ABCD'): M['Goods' + k] = T_('Goods', 2.2 + i * .7, (1, 1, 1))
def readm(p):
    d = open(p, 'rb').read(); nv, nt, ns = struct.unpack('<iii', d[4:16]); o = 16; S = []
    for _ in range(ns): l = struct.unpack('<i', d[o:o + 4])[0]; S.append(d[o + 4:o + 4 + l].decode()); o += 4 + l
    def g(c, t, w): nonlocal o; a = np.frombuffer(d, t, c * w, o).reshape(-1, w); o += a.nbytes; return a
    v, n, uv, c, T, mm = g(nv, '<f4', 3) / 100. * [1, -1, 1], g(nv, '<f4', 3) * [1, -1, 1], g(nv, '<f4', 2) * [1, -1] + [0, 1], g(nv, 'u1', 4) / 255., g(nt, '<i4', 3), g(nt, '<i4', 1)[:, 0]; return v, n, uv, c[:, :3], T, mm, S
CACHE = {}; missing = set()
def tris(v): return v
def mesh(name):
    """-> opaque dict(p,n,uv,c,m,idx) , glass dict"""
    if name in CACHE: return CACHE[name]
    v, n, uv, c, T, mm, S = readm(f'{MESH}/{name}.mbin'); c = np.ones_like(c) if name.startswith('weapons/') else c; out = []
    for glass in (0, 1):
        P, N, U, C, Q, I = [], [], [], [], [], []; k = 0
        for i, s in enumerate(S):
            isg = s in ('Glass', 'CarGlass'); 
            if isg != bool(glass): continue
            t = T[mm == i]; 
            if not len(t): continue
            u, j = np.unique(t, return_inverse=True); uu = uv[u].copy()
            if s in SIGNS: q = SIGN_ORDER.index(SIGNS[s]); uu = np.c_[np.mod(uu[:, 0], 1.0001), (np.clip(uu[:, 1], 0, 1) + (3 - q % 4)) / 4]; e = (LI[f'Print{q // 4}'], 1, (1, 1, 1), 1., 0, 0., 256)
            elif s in POST: q = POST_ORDER.index(POST[s]); uu = np.c_[(np.clip(uu[:, 0], 0, 1) + q % 2) / 2, (np.clip(uu[:, 1], 0, 1) + (1 - (q % 4) // 2)) / 2]; e = (LI[f'Print{4 + q // 4}'], 1, (1, 1, 1), 1., 0, 0, 0)
            elif s == 'RoadSign': e = (LI['Print3'], 1, (1, 1, 1), .5, 0, 0, 0); uu = np.c_[uu[:, 0], (uu[:, 1] + 0) / 4] if False else np.zeros_like(uu); e = C_((.015, .07, .30), .45)
            elif isg: e = C_((.5, .55, .55), .04)
            elif s in M: e = M[s]
            else: missing.add(s); e = C_((.6, 0, .6), .5)
            ly, sc, cl, r, m, em, f = e; P.append(v[u]); N.append(n[u]); U.append(uu * sc); C.append(np.clip(c[u] ** 1.0 * np.array(cl) / 4.5 if max(cl) > 1 else c[u] * np.array(cl), 0, 1)); Q.append(np.tile([ly, r * 255, m * 255, 0], (len(u), 1)) + [0, 0, 0, em * 255]); fl = f | (512 if max(cl) > 1 else 0); C[-1] = np.c_[C[-1], np.full(len(u), 0)]; Q[-1] = np.c_[Q[-1], np.full(len(u), fl)]; I.append(j.reshape(-1, 3) + k); k += len(u)
        out.append(None if not P else tuple(np.concatenate(a) for a in (P, N, U, C, Q, I)))
    CACHE[name] = out; return out
# ---------------------------------------------------------------- placement
INST = {}; SOLO = []; DOORS, ITEMS, SPAWN, LIGHTS, FIRES, PTS, TRIG, ROOMS, DEC, LOOSE = [], [], [], [], [], {}, {}, [], [], []
def put(n, x, y, z=None, yaw=0, s=1., pitch=0, roll=0): INST.setdefault(n, []).append([x, y, H(x, y) + .16 if z is None else z, yaw, s, pitch, roll])
def solo(n, x=0, y=0, z=0, yaw=0): SOLO.append((n, x, y, z, yaw))
def pt(n, x, y, z=None, yaw=0): PTS[n] = [round(x, 3), round(y, 3), round(Ez(y) if z is None else z, 3), yaw]
def light(x, y, z, c, i, r, g='', on=1, fl=0, room=-1, **k): LIGHTS.append(dict(p=[round(x, 2), round(y, 2), round(z, 2)], c=c, i=i, r=r, g=g, on=on, f=fl, room=room, **k))
def item(i, kind, mesh_, x, y, z, yaw=0, **k): ITEMS.append(dict(id=i, kind=kind, mesh=mesh_, p=[round(x, 3), round(y, 3), round(z, 3), yaw], **k))
def spawn(g, x, y, yaw, t=-1, s='wander'): SPAWN.append(dict(g=g, p=[round(x, 2), round(y, 2), yaw], t=t, s=s))
def door(i, m, x, y, z, yaw, cells, **k): DOORS.append(dict(id=i, mesh=m, p=[x, y, z, yaw], cells=cells, **k))
def decal(k, x, y, z, w, h=None, n=(0, 0, 1), rot=None): DEC.append([k, x, y, z, w, h or w, *n, rng.uniform(0, 6.28) if rot is None else rot])
def trig(n, x0, y0, x1, y1): TRIG[n] = [x0, y0, x1, y1]
WARM, COOL, SOD, RED, BLUE = [1, .78, .50], [.78, .90, 1], [1, .58, .22], [1, .08, .04], [.10, .22, 1]
def roadside(y, side, off): d, k = dirv(y); return CX(y) + side * off * float(k), y - side * off * float(d)
# ---- 1 the mountain road
ty = tang(4); solo('cars/SM_Truck', *roadside(4, 1, -1.2)[:2] if False else (CX(4) - .9, 4, Ez(4)), ty)
a = math.radians(ty); f = (math.cos(a), math.sin(a)); lf = (-f[1], f[0]); tx, tyy, tz = CX(4) - .9, 4, Ez(4); w = lambda u, v, z: (tx + f[0] * u + lf[0] * v, tyy + f[1] * u + lf[1] * v, tz + z)
pt('start_cab', *w(2.21, .62, 2.07), ty - 90 + 90); pt('start_out', *w(3.0, 2.4, 0), ty); pt('title_cam', *w(9.5, 4.2, 1.15), 0); pt('title_look', *w(1.5, -.4, 1.7), 0)
for v in (-.95, .95): x, y, z = w(3.72, v, .72); light(x, y, z, [1, .88, .68], 420, 34, 'truck', yaw=ty, pitch=-5, cone=24)
light(*w(2.75, 0, 1.75), [1, .5, .16], .35, 2.2, 'truck'); item('axe', 'axe', 'weapons/SM_Axe', *w(4.05, -.75, .98), ty + 86, roll=90); item('torch', 'torch', 'props/SM_Flashlight', *w(4.02, .30, 1.0), ty - 60); solo('props/SM_AmmoCrate', *w(4.15, -.1, 0), ty + 90); solo('props/SM_Crate' if False else 'props/SM_AmmoCrate', *w(4.1, -.7, 0), ty + 84); solo('props/SM_AmmoCrate', *w(4.12, -.35, .23), ty + 96)
item('1_photo', 'note', 'props/SM_PaperPhoto', *w(4.22, -.05, .235), ty + 70, note='N_photo', text='夹在挡风玻璃上的照片。不是我家的。\n上一个求救的人留下的，背面写着：\n“小满八岁，和爸爸在广播站。”') if False else None
for y in np.arange(-24, 170, 4): x, yy = roadside(y, 1, 5.3); put('props/SM_Guard', x, yy, Ez(yy) - .05, tang(y) - 180) if not (y in (92,)) else None
for y in np.arange(-10, 166, 28): x, yy = roadside(y, -1, 7.4); put('props/SM_Pole', x, yy, H(x, yy), tang(y) - 90)
put('props/SM_RoadSign', *roadside(33, 1, 6.2), None, tang(33) - 90 + 180 - 180 + 0); put('props/SM_KmStone', *roadside(24, 1, 5.0), None, tang(24) - 90)
WRECK = [('cars/SM_CarSedanX', 27, 1.6, 24), ('cars/SM_CarHatch', 40, -2.2, 160), ('cars/SM_CarSuvX', 58, 1.2, 95), ('cars/SM_CarVan', 63, -2.6, 12), ('cars/SM_CarPolice', 84, -1.5, 58), ('cars/SM_CarSedan', 101, 2.5, 186), ('cars/SM_CarPickup', 112, -2.4, 9), ('cars/SM_CarSedanX', 118, 1.0, 80), ('cars/SM_CarSuv', 131, 2.4, 200), ('cars/SM_CarHatch', 143, -1.0, 40), ('cars/SM_CarVan', 154, 2.3, 172)]
for n, y, o, r in WRECK: x, yy = roadside(y, 1, o); put(n, x, yy, Ez(yy), tang(y) - 90 + 90 + r)
solo('cars/SM_Bus', CX(134) - 3.4, 137, Ez(137), tang(137) + 9)
PX, PY = roadside(84, 1, -1.5); light(PX, PY, 1.9 + Ez(84), BLUE, 26, 16, 'siren1', fl=4); light(PX + .4, PY, 1.9 + Ez(84), RED, 24, 16, 'siren1', fl=5)
item('pistol', 'pistol', 'weapons/SM_Pistol', PX + 1.7, PY - 1.0, Ez(PY) + .04, 40, roll=90); item('1_duty', 'note', 'props/SM_Clipboard', PX + 1.75, PY - .15, Ez(PY) + .03, 20, note='', text='三号哨卡 值班记录\n\n第三天。奉命封路，只出不进。\n第四天。镇卫生院失守。老陈的闺女哮喘犯了，药在院里。他一个人回去拿，谁也拦不住。\n第五天。没人来换班。\n\n老陈说，只要电台里还能听见三下，就是他还活着。\n\n—— 值班民警 陈国栋（代签）')
item('1_am1', 'ammo9', 'props/SM_Ammo9', PX + 1.4, PY + .5, Ez(PY) + .03, 70, n=15); item('1_b1', 'bandage', 'props/SM_Bandage', *roadside(63, 1, -4.3), Ez(63) + .03, 0); item('1_am2', 'ammo9', 'props/SM_Ammo9', *roadside(117, 1, -.6), Ez(117) + .03, 0, n=15); item('1_b2', 'bandage', 'props/SM_Bandage', *roadside(146, 1, -3.4), Ez(146) + .03, 0)
item('1_poster', 'note', 'props/SM_PaperA', *roadside(41.8, 1, -.4), Ez(41.8) + .02, 30, note='N_notice1', text='#')
for y, o, yw, t, s, g in ((36, 1.5, 250, 0, 'feed', 'a0'), (52, -2, 90, 2, 'wander', 'a1'), (66, 2.2, 200, 1, 'wander', 'a1'), (74, -3, 0, 4, 'crawl', 'a1'), (97, 1, 270, 0, 'wander', 'a2'), (104, -2.5, 270, 11, 'wander', 'a2'), (109, 3, 270, 2, 'feed', 'a2'), (121, -1, 270, 6, 'wander', 'a3'), (126, 2.8, 270, 0, 'wander', 'a3'), (133, 1.2, 270, 1, 'wander', 'a3'), (139, 2.2, 270, 14, 'crawl', 'a3'), (148, -2.8, 270, 12, 'wander', 'a3'), (157, .5, 270, 1, 'wander', 'a3')): x, yy = roadside(y, 1, o); spawn(g, x, yy, yw, t, s)
def tr(n, y0, y1, hw=9): x0 = min(CX(y0), CX(y1)) - hw; x1 = max(CX(y0), CX(y1)) + hw; trig(n, x0, y0, x1, y1)
tr('t_walk1', 24, 60); tr('t_police', 79, 100); tr('t_mid1', 114, 140); tr('t_block', 158, 176); trig('t_gas', -30, 183, 8, 206)
for i, y in enumerate((9, 18, 30, 44, 56, 70, 80)): pt(f'r1_{i}', *roadside(y, 1, (3, 2, -2.5, 1.5, -1.5, 1.5, 1.5)[i]))
pt('r1_7', PX + 1.75, PY - 1.0); 
for i, y in enumerate((95, 110, 124, 137, 150, 166)): pt(f'r1_{8 + i}', *roadside(y, 1, (.5, 0, 3.2, 2.2, .3, 0)[i]))
pt('r1_14', -8, 178); pt('r1_15', -12, 188); pt('ck2', -7.5, 181, None, 125)
pt('r1_0b', *w(4.6, -1.2, 0)); 
# ---- 2 petrol station
G = 3.3; solo('town/SM_Gas', 0, 0, G); solo('cars/SM_Tanker', -1.2, 214.5, G + .05, 172); put('cars/SM_CarSedan', -13.2, 183.3, G, 200); put('cars/SM_CarSuvX', -22.6, 208.2, G, 12); put('cars/SM_CarPickup', -30.5, 181.2, G, 95)
door('store_front', 'town/SM_DoorGlass', -25.98, 194.05, G + .05, 90, [-26.8, 193.9, -25.3, 195.9]); door('store_front2', 'town/SM_DoorGlass', -25.98, 195.75, G + .05, 270, [-26.8, 194.9, -25.3, 195.9], mirror=1); door('store_back', 'town/SM_DoorSteel', -38, 201.37, G + .05, 270, [-38.8, 200.2, -37.2, 201.5]); door('roller', 'town/SM_Roller', -47, 212.06, G, 0, [-49.2, 211.4, -44.8, 212.8], slide=[0, 0, 3.1], max=0)
light(-16, 196, G + 4.5, COOL, 90, 24, 'gas', 0, 1); light(-21, 190, G + 4.5, COOL, 55, 18, 'gas', 0, 2); light(-32, 191, G + 2.8, COOL, 26, 11, 'gas', 0, 2, 0); light(-32, 200, G + 2.8, COOL, 26, 11, 'gas', 0, 1, 0); light(-47, 210.6, G + 3.1, SOD, 60, 18, 'exit2', 0, 1); light(-52.4, 186, G + 2.1, WARM, 26, 12, 'gas', 0, 1); light(-29.6, 198, G + 1.6, [1, .45, .15], 1.4, 4, 'candle', 1, 1, 0)
ROOMS += [[-38, 186, -26, 204, G + 3.05]]; solo('props/SM_Generator', -52.5, 185.6, G, 90); item('gen', 'use', '', -52.5, 186.4, G + .8); item('candy', 'candy', 'props/SM_Candy', -28.05, 197.2, G + 1.05, 20); item('2_moll', 'molotov', 'weapons/SM_Molotov', -28.0, 199.3, G + 1.15, 0, n=2); item('2_am', 'ammo9', 'props/SM_Ammo9', -27.9, 200.0, G + 1.05, 30, n=30); item('2_bd', 'bandage', 'props/SM_Bandage', -36.8, 192.9, G + .05, 10, n=1); item('2_bd2', 'bandage', 'props/SM_Bandage', -50.4, 184.0, G, 50, n=1); item('2_am2', 'ammo9', 'props/SM_Ammo9', -51.0, 187.6, G, 50, n=15)
item('2_paper', 'note', 'props/SM_PaperA', -28.1, 198.6, G + 1.055, 80, note='N_paper', text='#'); item('2_diary', 'note', 'props/SM_Clipboard', -37.0, 203.2, G + .06, 30, note='', text='店主的记账本，最后一页：\n\n“发电机没坏，是我关的。\n那东西一响，山那边的都会来。\n\n上回开了二十分钟。\n我老婆就是那二十分钟没的。\n\n要出后门，只能开它。\n出去的人，替我把灯关了。”')
for i, (x, y) in enumerate(((-24.4, 187.4), (-23.7, 187.9), (-55.0, 208.6), (-54.2, 209.4), (-40.0, 184.0))): pt(f'barrel2_{i}', x, y, G); LOOSE.append(dict(mesh='props/SM_Barrel', p=[x, y, G, i * 40], tag=f'barrel2_{i}'))
for x, y, yw, t, s, g in ((-17, 197, 200, 11, 'wander', 'b0'), (-10, 203, 270, 0, 'feed', 'b0'), (-23, 192, 0, 2, 'wander', 'b0'), (-33, 189, 90, 11, 'sit', 'b0'), (-30, 201.6, 0, 3, 'wander', 'b0'), (-36.2, 197, 0, 1, 'lie', 'b0'), (-46, 206, 270, 0, 'wander', 'b1'), (-53, 203, 0, 11, 'lie', 'b1')): spawn(g, x, y, yw, t, s)
for x, y in ((-6, 180), (-3, 186), (-9, 201), (-20, 181), (-62, 197), (-61, 193.5), (-61.5, 200)): spawn('w21', x, y, 180)
trig('t_store', -37.6, 187, -26.6, 203.4); trig('t_yard', -56, 182, -38.4, 212); trig('t_roller', -51, 205, -43, 212); trig('t_out2', -52, 214.5, -42, 226); trig('t_clinic', -16, 240.5, 16, 252)
for i, (x, y) in enumerate(((-9, 185), (-15, 187), (-22, 194), (-26, 194.9), (-28.8, 194.9), (-29.2, 197.3), (-30, 194.6), (-36.6, 194.6), (-37, 200.7), (-39.5, 200.7), (-46, 196), (-50.6, 188), (-52.4, 187.6), (-47, 208.5), (-47, 214), (-47, 222), (-40, 231), (-18, 235), (0, 238), (0, 246))): pt(f'r2_{i}', x, y)
pt('ck3', 0, 243, None, 90)
fence_y = 238.5
# ---- 3 clinic
solo('town/SM_Clinic', 0, 0, G); 
for i, x in (('clinic_front', -1.3), ): door('clinic_front', 'town/SM_DoorGlass', -1.27, 256, G + .05, 0, [-1.3, 255.2, 1.3, 256.8]); door('clinic_front2', 'town/SM_DoorGlass', 1.27, 256, G + .05, 180, [-.1, 255.2, 1.3, 256.8], mirror=1)
door('pharm', 'town/SM_DoorWood', -1.6, 270.5, G + .05, 90, [-2.4, 270.4, -.8, 271.6], locked=True); door('ward1', 'town/SM_DoorWard', -1.6, 281.0, G + .05, 90, [-2.4, 280.9, -.8, 282.1]); door('ward2', 'town/SM_DoorWard', -1.6, 291.5, G + .05, 90, [-2.4, 291.4, -.8, 292.6]); door('nurse', 'town/SM_DoorWard', 1.6, 269.45, G + .05, 90, [.8, 269.3, 2.4, 270.5]); door('office3', 'town/SM_DoorWood', 1.6, 278.05, G + .05, 90, [.8, 277.9, 2.4, 279.1]); door('clinic_back', 'town/SM_DoorSteel', .62, 297, G + .05, 180, [-.8, 296.3, .8, 297.8], locked=True)
ROOMS += [[-12, 256, 12, 266, G + 3.2], [-1.6, 266, 1.6, 297, G + 3.2], [-12, 266, -1.6, 276, G + 3.2], [-12, 276, -1.6, 287, G + 3.2], [-12, 287, -1.6, 297, G + 3.2], [1.6, 266, 12, 275, G + 3.2], [1.6, 275, 12, 285, G + 3.2], [1.6, 285, 12, 297, G + 3.2]]
light(-7, 260.5, G + 3.0, COOL, 13, 9, 'clinic', 1, 2, 1); light(6.5, 260.5, G + 3.0, COOL, 7, 8, 'clinic', 1, 3, 1); light(0, 275, G + 3.0, COOL, 10, 8.5, 'clinic', 1, 2, 2); light(0, 293, G + 3.0, [.5, 1, .6], 5, 7, 'clinic', 1, 1, 2); light(-7, 271, G + 3.0, COOL, 9, 8, 'clinic', 1, 1, 3); light(7, 290, G + 3.0, COOL, 7, 9, 'clinic', 1, 2, 8); light(0, 284, G + 2.7, RED, 34, 15, 'alarm', 0, 4, 2); light(0, 268, G + 2.7, RED, 30, 14, 'alarm', 0, 4, 2); light(0, 252.4, G + 2.9, COOL, 20, 12, 'clinic', 1, 2)
item('keys', 'keys', 'props/SM_Keys', 1.75, 268.6, G + 1.55, 90) if False else item('keys', 'keys', 'props/SM_Keys', 4.6, 267.75, G + .78, 0, pitch=-90); item('meds', 'use', '', -10.9, 267.0, G + 1.45); item('3_log', 'note', 'props/SM_Clipboard', -5.0, 270.9, G + .95, 200, note='', text='药品出库登记\n\n第一天　退烧药　全部出完\n第二天　纱布　全部出完\n第三天　（被划掉）\n第四天　沙丁胺醇气雾剂 ×2　取走人：陈国栋\n\n备注栏里有一行小字：\n“闺女等着用。钱压在秤底下了。”')
item('shotgun', 'shotgun', 'weapons/SM_Shotgun', 7.2, 278.5, G + .82, 30, roll=90); item('3_sh', 'shell', 'props/SM_Shells', 6.4, 278.4, G + .79, 10, n=6); item('3_sh2', 'shell', 'props/SM_Shells', 9.4, 286.2, G + .05, 60, n=6); item('3_b', 'bandage', 'props/SM_Bandage', 10.6, 270, G + .81, 20, n=1); item('3_b2', 'bandage', 'props/SM_Bandage', -5.4, 270.8, G + .96, 20, n=1); item('3_am', 'ammo9', 'props/SM_Ammo9', 7.9, 278.8, G + .79, 0, n=15); item('3_draw', 'note', 'props/SM_PaperDraw', 5.6, 267.8, G + .79, 170, note='N_drawing', text='#'); item('3_warn', 'note', 'props/SM_PaperA', 5.2, 262.7, G + 1.16, 180, note='N_notice2', text='#')
for x, y, yw, t, s, g in ((-7.5, 259.2, 0, 2, 'sit', 'c0'), (8.4, 264.4, 90, 3, 'feed', 'c0'), (.7, 273.2, 270, 0, 'sit', 'c0'), (-.8, 279, 90, 3, 'sit', 'c0'), (.6, 286.2, 270, 2, 'lie', 'c0'), (-.5, 290.6, 270, 11, 'sit', 'c0'), (-7.5, 280.5, 0, 0, 'lie', 'c0'), (-8, 291, 0, 12, 'sit', 'c0'), (5, 281.8, 180, 1, 'sit', 'c0'), (7.6, 272.2, 180, 3, 'sit', 'c0'), (-7, 272.4, 90, 3, 'lie', 'c0'), (-6, 263.6, 270, 13, 'hunt', 'c1'), (3, 259, 270, 0, 'wander', 'c1'), (-8, 293.5, 0, 6, 'hunt', 'c2'), (8, 293, 180, 14, 'hunt', 'c2'), (0, 263, 90, 1, 'hunt', 'c2'), (4, 261, 90, 0, 'hunt', 'c2'), (-4, 261, 90, 2, 'hunt', 'c2'), (-2, 254, 90, 11, 'hunt', 'c2')): spawn(g, x, y, yw, t, s)
trig('t_lobby', -11.8, 256.6, 11.8, 265); trig('t_corr', -1.5, 266.4, 1.5, 270); trig('t_wall', -1.6, 272, 1.6, 279); trig('t_out3', -6, 298.6, 6, 308); trig('t_street', -9, 312, 9, 320); pt('c_break', 0, 257, G + 1.5)
for i, (x, y) in enumerate(((0, 253), (-.6, 256.2), (0, 262), (0, 268), (.8, 269.9), (2.9, 269.9), (4.6, 268.9), (2.9, 269.9), (0, 270.2), (0, 277.4), (.6, 278.5), (2.8, 278.5), (6.6, 277.1), (2.9, 278.5), (0, 277.6), (0, 271), (-1.2, 271), (-3, 271), (-6.5, 268.6), (-10.4, 268.1), (-6.5, 268.6), (-3, 271), (0, 271), (0, 283), (0, 293), (0, 295.8), (0, 300), (0, 307), (CX(316), 316))): pt(f'r3_{i}', x, y)
pt('ck4', CX(315), 315, None, 90)
for x, y in ((-14, 246), (14, 247), (-13, 303), (12, 304)): put('props/SM_Trash', x, y, None, rng.uniform(0, 360))
put('cars/SM_CarVan', -8.6, 247.6, G, 20); put('cars/SM_CarHatch', 9.5, 249.5, G, 250); put('props/SM_Barrier', 3.2, 241, None, 10); put('props/SM_Barrier', -3.9, 240.7, None, -14); [put('props/SM_Sandbags', x, 241.6, None, r) for x, r in ((-6.6, 5), (6.4, -8))]
# ---- 4 the old street
order = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]; W_S = [5.2, 6.4, 4.6, 5.6, 4.4, 7.2, 6.8, 5.0, 5.8, 4.8, 6.0, 5.4]; OPEN = {0, 2, 3, 5, 7, 10}; loot = []
for side in (-1, 1):
    y = 317.0; k = 0 if side < 0 else 6
    while y < 437:
        i = order[k % 12]; wd = W_S[i]; gap = 2.6 if k in (3, 8, 10, 15) else 0
        if gap: loot.append(('alley', side, y + 1.3)); y += gap
        yc = y + wd / 2; x, yy = roadside(yc, side, 6.0); hd = tang(yc); yaw = hd - 90 if side > 0 else hd + 90; yaw = hd + 180 if False else (hd + 90 if side > 0 else hd - 90); solo(f'town/SM_Shop{i:02d}', x, yy, Ez(yc) + .0, yaw - 90 + 0)
        if i in OPEN: loot.append(('shop', side, yc, i, x, yy, yaw))
        y += wd + .02; k += 1
def inshop(L, u, v):
    """u across, v into the shop"""
    _, side, yc, i, x, y, yaw = L; a = math.radians(yaw); return x - math.cos(a) * v - math.sin(a) * u, y - math.sin(a) * v + math.cos(a) * u
shops = [L for L in loot if L[0] == 'shop']; alleys = [L for L in loot if L[0] == 'alley']
for L in shops: a = [inshop(L, u, v) for u, v in ((-2, .2), (2, .2), (2, 6.8), (-2, 6.8))]; ROOMS.append([min(p[0] for p in a), min(p[1] for p in a), max(p[0] for p in a), max(p[1] for p in a), Ez(L[2]) + 3.2])
def rid(k): return len(ROOMS) - len(shops) + k
for k, (n, kind, ms, c, u, v, h) in enumerate((('4_am1', 'ammo9', 'Ammo9', 15, .3, 6.1, .98), ('4_sh1', 'shell', 'Shells', 6, -.3, 6.1, .98), ('4_mo', 'molotov', 'Molotov', 1, .2, 6.1, 1.1), ('4_b1', 'bandage', 'Bandage', 1, -.2, 6.1, .98), ('4_sh2', 'shell', 'Shells', 6, .4, 6.1, .98), ('4_am2', 'ammo9', 'Ammo9', 30, 0, 6.1, .98), ('4_b2', 'bandage', 'Bandage', 1, 0, 6.1, .98), ('4_mo2', 'molotov', 'Molotov', 2, 0, 6.1, 1.1))):
    L = shops[k % len(shops)]; x, y = inshop(L, u + (.5 if k >= len(shops) else 0), v); item(n, kind, ('weapons/SM_' if ms == 'Molotov' else 'props/SM_') + ms, x, y, Ez(L[2]) + h + .05, 30 * k, n=c)
for k, L in enumerate(shops): x, y = inshop(L, 0, 2.6); (k % 2 == 0) and light(x, y, Ez(L[2]) + 2.7, WARM if k % 4 else COOL, 16, 9, 'street', 1, 1 + k % 2, rid(k)); (k % 3 == 1) and spawn('d1' if L[2] < 380 else 'd3', x, y, 0, -1, 'lie')
x, y = inshop(shops[1], -.6, 6.1); item('4_poster', 'note', 'props/SM_PaperA', x, y, Ez(y) + 1.03, 0, note='N_missing1', text='#')
for y in np.arange(322, 436, 9.5): hd = tang(y); z = Ez(y) + 5.2 + .4 * math.sin(y); put('props/SM_LanternWire', CX(y), y, z, hd - 90, 1.0); [put('props/SM_Lantern', *roadside(y, 1, o), z - .75 * (1 - (o / 5.6) ** 2) - .02, rng.uniform(0, 90), rng.uniform(.95, 1.15)) for o in (-3.9, -1.3, 1.3, 3.9)]
for i, y in enumerate(np.arange(326.7, 436, 19)): light(CX(y), y, Ez(y) + 4.1, [1, .26, .09], 34, 14, 'street', 1, 1)
for i, y in enumerate(np.arange(320, 438, 23)): s = 1 if i % 2 else -1; x, yy = roadside(y, s, 5.1); put('props/SM_PoleHorn' if i % 2 == 0 else 'props/SM_StreetLamp', x, yy, Ez(y), tang(y) + (180 if s > 0 else 0) - 0 if i % 2 else tang(y) - 90); (i % 2) and light(*roadside(y, s, 3.5), Ez(y) + 6.2, SOD, 105, 19, 'street', 1, 2 if i == 3 else 1)
for n, y, o, r in (('cars/SM_CarVan', 338, 1.4, 60), ('cars/SM_CarSedanX', 356, -2.0, 20), ('cars/SM_CarHatch', 389, 2.2, 150), ('cars/SM_CarSuv', 411, -1.9, 340), ('cars/SM_CarPolice', 428, 1.5, 78)): x, yy = roadside(y, 1, o); put(n, x, yy, Ez(yy), tang(y) + r)
for i, (y, o) in enumerate(((329, -4.4), (330, 4.3), (347, -4.2), (362, 4.2), (371, -4.3), (398, 4.3), (404, -4.3), (420, 4.2))): x, yy = roadside(y, 1, o); put(('props/SM_Stall', 'props/SM_Scooter', 'props/SM_Trash', 'props/SM_Stall')[i % 4], x, yy, Ez(yy) + .02, tang(y) + (90 if o > 0 else -90) + rng.uniform(-14, 14))
for y, o in ((334, 4.4), (351, 4.5), (366, -4.5), (384, -4.4), (401, 4.6), (415, 4.4)): x, yy = roadside(y, 1, o); put('props/SM_BottleCrate', x, yy, Ez(yy) + .02, rng.uniform(0, 90)); put('props/SM_BottleCrate', x + .1, yy + .45, Ez(yy) + .02, rng.uniform(0, 90))
for i, (y, o) in enumerate(((374, 2.0), (375, 2.7), (394, -3.2), (394.7, -2.6), (408, 1.0), (424.5, -2.5))): x, yy = roadside(y, 1, o); pt(f'barrel4_{i}', x, yy, Ez(yy)); LOOSE.append(dict(mesh='props/SM_Barrel', p=[x, yy, Ez(yy), i * 50], tag=f'barrel4_{i}'))
for y, o, t, s, g in ((331, 1, 0, 'wander', 'd0'), (337, -3, 2, 'feed', 'd0'), (346, 2, 11, 'wander', 'd0'), (353, 0, 14, 'crawl', 'd0'), (360, -2, 1, 'wander', 'd1'), (365, 2, 0, 'wander', 'd1'), (370, 0, 6, 'wander', 'd1'), (376, -3, 12, 'wander', 'd1'), (396, 0, 5, 'hunt', 'd2'), (401, 2, 0, 'hunt', 'd2'), (403, -3, 1, 'hunt', 'd2'), (414, 1, 16, 'hunt', 'd3'), (418, -2, 2, 'hunt', 'd3'), (422, 2, 10, 'hunt', 'd3'), (431, 0, 13, 'wander', 'd3')): x, yy = roadside(y, 1, o); spawn(g, x, yy, 270, t, s)
pt('butcher', *roadside(397, 1, 3)); [trig(n, CX((a + b) / 2) - 9, a, CX((a + b) / 2) + 9, b) for n, a, b in (('t_d1', 324, 345), ('t_d2', 350, 372), ('t_d3', 378, 402), ('t_d4', 404, 430), ('t_bridge', 441, 470), ('t_dad', 471.5, 488), ('t_hill', 492, 506))]
FIRES += [[*roadside(341.5, 1, 3.6), Ez(341) + .5, .75], [*roadside(387, 1, -3.4), Ez(387) + .3, 1.0], [*roadside(433, 1, 3.4), Ez(433) + .3, .8]]; [put('props/SM_Barrel', f_[0], f_[1], Ez(f_[1]), 0) for f_ in FIRES[:1]]
i = 0
for y, o in ((322, 0), (333, -2.6), (345, -.5), (358, 1.8), (368, -1), (380, -1.2), (392, 0), (402, -1.2), (413, 1.4), (425, -1.4), (436, 0), (446, 0), (458, 0), (468, 0), (475.5, 0)): pt(f'r4_{i}', *roadside(y, 1, o)); i += 1
# ---- bridge
solo('town/SM_Bridge', 0, 0, 5.0); pt('dad', .7, 480.8, 5.0, 82); put('cars/SM_CarPoliceX', -1.9, 485.0, 5.0, 28); light(-1.7, 484.8, 7.0, BLUE, 42, 22, 'siren', fl=4); light(-2.2, 485.1, 7.0, RED, 38, 22, 'siren', fl=5); [put('props/SM_Barrier', x, 488.6, None, r) for x, r in ((-3.6, 4), (3.7, -8))]; put('props/SM_Cone', 1.8, 484.6, 5.0); put('props/SM_Cone', 2.7, 482.7, 5.0, 0, 1, 78)
item('dadbody', 'use', '', .7, 480.8, 5.4)
for y in (462.0, 474.4): [light(s * 3.9, y, 6.75, WARM, 7, 8, 'street', 1, 1) for s in (-1,)]
for y, o in ((482.8, 2.2), (491, .6), (499, 0), (506, 0)): pt(f'r4_{i}', o if y < 488 else CX(y) + o, y); i += 1
# ---- 5 hill and radio station
S_ = 18.0; solo('town/SM_Station', 0, 0, S_); solo('town/SM_Mast', 15.5, 596.5, S_ + .1); pt('ck5', CX(505), 505, None, tang(505)); pt('speaker', 15.5, 596.5, S_ + 10); [light(15.5, 596.5, S_ + z, RED, 30 if z > 40 else 14, 40 if z > 40 else 16, 'mast', 1, 3) for z in (46.5, 16)]
for y in (512, 526, 540, 552): x, yy = roadside(y, -1, 5.2); put('props/SM_Pole', x, yy, H(x, yy), tang(y) - 90)
door('gate5', 'town/SM_Gate', 0, 558, S_ - .1, 0, [-2.8, 557.4, 2.8, 558.6], slide=[5.5, 0, 0], max=0); door('studio', 'town/SM_DoorStudio', -.58, 590, S_ + .05, 0, [-.8, 589.3, .8, 590.7]); ROOMS += [[-3, 590, 7, 602, S_ + 3.1], [-9, 590, -3, 602, S_ + 3.1]]
light(2, 596, S_ + 2.7, WARM, 24, 12, 'station', 0, 1, len(ROOMS) - 2); light(-6, 596, S_ + 2.7, WARM, 14, 9, 'studio', 1, 1, len(ROOMS) - 1); light(1.4, 588.6, S_ + 2.9, SOD, 46, 18, 'station', 0, 1); light(-18, 570, S_ + 5.6, COOL, 110, 27, 'station', 0, 1); light(16, 566, S_ + 5.6, COOL, 110, 27, 'station', 0, 1); [put('props/SM_StreetLamp', x, y, S_, r) for x, y, r in ((-19.7, 570, 0), (17.7, 566, 180))]
item('tx', 'use', '', 5.9, 594.6, S_ + 1.35); item('crate5', 'x', '', 0, 0, -50)
for n, k, ms, x, y, c in (('5_am1', 'ammo9', 'Ammo9', -6.0, 582, 30), ('5_am2', 'ammo9', 'Ammo9', -5.7, 582.3, 30), ('5_sh1', 'shell', 'Shells', -5.2, 582, 8), ('5_sh2', 'shell', 'Shells', 9.6, 580.2, 8), ('5_am3', 'ammo9', 'Ammo9', 9.2, 580.0, 30), ('5_b1', 'bandage', 'Bandage', -6.5, 582.1, 1), ('5_b2', 'bandage', 'Bandage', 9.9, 579.8, 1), ('5_mo', 'molotov', 'Molotov', 8.7, 580.3, 3)): item(n, k, ('weapons/SM_' if ms == 'Molotov' else 'props/SM_') + ms, x, y, S_ + (.26 if ms != 'Molotov' else .33), rng.uniform(0, 90), n=c)
for x, y in ((-5.9, 582.1), (-5.1, 582.1), (9.7, 580.0), (8.9, 580.2)): put('props/SM_AmmoCrate', x, y, S_, rng.uniform(-9, 9))
for x, y, r in ((-7, 579.5, 0), (-10, 576, 40), (7, 577.5, -10), (11, 575, -30), (0, 574.5, 0), (-3, 583.5, 90)): put('props/SM_Sandbags', x, y, S_, r)
for i, (x, y) in enumerate(((-15, 562), (12.5, 562.6), (-2.2, 568.2), (18.8, 577.6), (-17.5, 584))): pt(f'barrel5_{i}', x, y, S_); LOOSE.append(dict(mesh='props/SM_Barrel', p=[x, y, S_, i * 70], tag=f'barrel5_{i}'))
put('cars/SM_CarHatch', -17.5, 591, S_, 80); put('cars/SM_CarPickup', -14.5, 602.6, S_, 5); LOOSE.append(dict(mesh='town/SM_Breach', p=[23, 577, S_, 0], tag='breach')); trig('breach_cells', 22, 573, 24.2, 581)
pt('breach', 23, 577, S_ + 1); pt('girl_gate', 1.4, 563.5, S_, 270); pt('girl_in', -5.8, 594.5, S_, 270); pt('girl_truck', 2.0, 571.2, S_, 90); pt('soldier', -1.8, 566.8, S_, 60); pt('girl_board', 3.2, 566.0, S_, 90); pt('rescue_from', CX(512), 512, None, 90); pt('rescue_to', 1.6, 561.5, S_, 90); pt('ck6', .4, 573.6, S_, 270); pt('end_seat', 21.7, 588.2, S_ + .05, 8)
trig('t_gate', -6, 551, 6, 557.6); trig('t_studio', -2.8, 590.4, 6.8, 601.6)
for g, L in (('w51', ((CX(530), 530), (CX(526) + 1, 526), (CX(534) - 1, 534))), ('w52', ((31, 577), (33, 574), (32, 580), (CX(530), 530))), ('w53', ((31, 577), (33, 575), (32, 580), (CX(530), 530), (CX(526), 526)))): [spawn(g, x, y, 90, -1, 'hunt') for x, y in L]
for i, (x, y) in enumerate(((CX(515), 515), (CX(526), 526), (CX(538), 538), (0, 549), (0, 555), (1, 561.6), (1, 570), (1.5, 580), (0, 587.6), (0, 592), (4.4, 594.4), (0, 592), (0, 586.5), (.5, 581.5))): pt(f'r5_{i}', x, y)
# ---- townscape behind the street, wires, trees, plants, litter
for i in range(26): sd = 1 if i % 2 else -1; y = 250 + i * 7.6; x = CX(y) + sd * (24 + (i * 7919 % 13)); (y > 312 or abs(x) > 26) and solo(f'town/SM_Shop{(i * 5) % 12:02d}', x, y, H(x, y) + .1, (180 if sd > 0 else 0) + rng.uniform(-9, 9) - 90 + (0))
solo('props/SM_Rubble', 24.5, 577, S_ - .3) if False else None
def trees():
    """plants are placed by slope and by distance from the route; tree kinds are built in the browser"""
    out = {k: [] for k in ('fir', 'broad', 'bush', 'fern', 'grass', 'weed')}; N = 60000; x = rng.uniform(-150, 170, N); y = rng.uniform(-90, 680, N); c = cx(y); d = x - c; inpad = np.zeros(N, bool)
    for x0, y0, x1, y1, _ in PADS: inpad |= (x > x0 - 2) & (x < x1 + 2) & (y > y0 - 2) & (y < y1 + 2)
    town = (y > 238) & (y < 446) & (np.abs(d) < 48); river = np.abs(y - RIVER_Y + 5 * np.sin(x / 26)) < 14; edge = np.where(d < 0, -d - np.where(y < 172, 7.6, 6.2), d - np.where(y < 172, 7.0, 6.2)); ok = (edge > 0) & ~inpad & ~river & ~town; far = np.abs(d); r = rng.random(N); z = flat(x, y); dens = fbm(x / 22, y / 22, 3, 5); q = rng.random(N)
    for i in np.where(ok & (r < .10 * dens * 2.0) & (edge > 1.2) & (far < 130))[0]: out['fir' if q[i] < .42 else 'broad'].append([x[i], y[i], z[i], rng.uniform(0, 6.28), rng.uniform(.75, 1.35)])
    for i in np.where(ok & (r > .3) & (r < .44) & (edge > .4) & (far < 40) & (dens > .4))[0]: out['bush'].append([x[i], y[i], z[i], rng.uniform(0, 6.28), rng.uniform(.6, 1.3)])
    for i in np.where(ok & (r > .5) & (r < .62) & (edge > .2) & (far < 26) & (dens > .45))[0]: out['fern'].append([x[i], y[i], z[i], rng.uniform(0, 6.28), rng.uniform(.6, 1.2)])
    M2 = 90000; yy = rng.uniform(-20, 600, M2); s = rng.choice([-1, 1], M2); e = rng.exponential(2.6, M2); w_ = np.where(yy < 172, 5.9, 5.0); xx = cx(yy) + s * (w_ + e); okk = ~(((yy > 176) & (yy < 236) & (xx < 0) & (xx > -56)) | ((yy > 239) & (yy < 446)) | ((yy > 446) & (yy < 488)) | ((yy > 557) & (yy < 607) & (np.abs(xx) < 23))) & (np.abs(e) < 13); keep = okk & (fbm(xx / 4, yy / 4, 3, 8) > .42); zz = flat(xx, yy); sel = np.where(keep)[0][:26000]; out['grass'] = np.c_[xx[sel], yy[sel], zz[sel], rng.uniform(0, 6.28, len(sel)), rng.uniform(.6, 1.35, len(sel))].tolist()
    for x0, y0, x1, y1, lv in ((-56, 182, -38, 212, 3.3), (-24, 240, 24, 255, 3.3), (-24, 298, 24, 312, 3.3), (-24, 559, 22.5, 589, 18), (-51, 213, -41, 236, 3.3)):
        n = int((x1 - x0) * (y1 - y0) * 1.1); X, Y_ = rng.uniform(x0, x1, n), rng.uniform(y0, y1, n); k = (fbm(X / 3, Y_ / 3, 3, 21) > .60) & (np.abs(X) > 3.2); out['weed'] += np.c_[X[k], Y_[k], np.full(k.sum(), lv - .02), rng.uniform(0, 6.28, k.sum()), rng.uniform(.4, .9, k.sum())].tolist()
    def vista(t): a = math.degrees(math.atan2(t[1] - 588.2, t[0] - 21.7)) - 10; r = math.hypot(t[1] - 588.2, t[0] - 21.7); return abs((a + 180) % 360 - 180) < 27 and r < 135          # the last scene looks out over the valley
    for k in ('fir', 'broad', 'bush'): out[k] = [t for t in out[k] if not vista(t)]
    return out
def litter():
    for y in np.arange(12, 170, 6.5): x, yy = roadside(y, 1, rng.uniform(-4, 4)); decal('leaves', x, yy, Ez(yy) + .012, rng.uniform(1.2, 2.6)); (rng.random() < .5) and decal('dirt', *roadside(y + 3, 1, rng.uniform(-3, 3)), Ez(y + 3) + .011, rng.uniform(1.5, 3.4))
    for y, o, k, w_ in ((36, 1.5, 'blood0', 1.9), (38.5, .6, 'blood2', 3.2), (58, -.4, 'blood4', 2.4), (66, 1.8, 'blood5', 1.8), (86, 1.1, 'blood0', 2.2), (88.5, 2.2, 'blood2', 3.4), (109, 2.8, 'blood0', 2.0), (124, .3, 'blood4', 2.6), (140, 1.8, 'blood5', 2.2), (152, -.6, 'blood2', 3.0), (337, -2.8, 'blood0', 2.0), (348, .8, 'blood4', 2.8), (366, 1, 'blood5', 2), (397, 1.5, 'blood0', 2.8), (400, -1, 'blood2', 3.6), (419, .4, 'blood4', 2.8), (470, -.8, 'blood2', 3.4), (479, 1.2, 'blood5', 2.0), (452, 1.5, 'blood4', 2.2)): x, yy = roadside(y, 1, o); decal(k, x, yy, Ez(yy) + .017, w_)
    for x, y, k, w_ in ((-10, 203, 'blood0', 1.8), (-23, 193, 'blood4', 2.2), (-30.2, 199.4, 'blood2', 2.8), (-36, 197.2, 'blood0', 1.6), (-40, 200.6, 'blood4', 1.8), (-52, 203, 'blood5', 1.8), (-47, 208, 'dirt', 4), (-7, 259.5, 'blood5', 1.6), (8.3, 264.2, 'blood0', 1.7), (.2, 267.5, 'blood2', 3.0), (0, 274, 'blood4', 2.0), (-.3, 279.6, 'blood0', 1.5), (.4, 286.4, 'blood5', 1.8), (0, 291, 'blood2', 2.6), (-7.4, 281, 'blood0', 1.7), (-5, 272, 'blood4', 1.8), (6, 282, 'blood5', 1.6), (7, 291, 'blood0', 1.9), (0, 259, 'dirt', 4.4), (0, 254, 'leaves', 2.6), (-33, 194, 'dirt', 3.6)): decal(k, x, y, G + .062 if 256 < y < 297 or (-38 < x < -26 and 186 < y < 204) else G + .012, w_)
    for k, x, y, z, w_, h, n in (('blood3', -1.505, 274.6, G + 1.25, .8, 1.0, (1, 0, 0)), ('note', -1.505, 276.6, G + 1.55, 1.9, .8, (1, 0, 0)), ('wblood', 1.505, 283.6, G + 1.6, 1.8, .75, (-1, 0, 0)), ('blood3', 1.505, 291, G + 1.1, .9, 1.1, (-1, 0, 0)), ('slogan', 11.0, 255.85, G + 1.6 + 2.0, 4.2, 1.4, (0, -1, 0)), ('wblood', -7, 266.1, G + 1.7, 2.0, .83, (0, -1, 0)) , ('blood3', -37.86, 196.8, G + 1.2, .8, 1.0, (1, 0, 0)), ('slogan', 12.5, 557.86, S_ + 1.35, 5.4, 1.8, (0, -1, 0))): decal(k, x, y, z, w_, h, n, 0)
    for i, (x, y, z, n) in enumerate(((-3.4, 265.88, G + 1.6, (0, -1, 0)), (-4.4, 265.88, G + 1.55, (0, -1, 0)), (1.488, 272.6, G + 1.6, (-1, 0, 0)), (-1.488, 268.4, G + 1.6, (1, 0, 0)), (3.0, 265.88, G + 1.62, (0, -1, 0)), (-26.14, 192.7, G + 1.55, (-1, 0, 0)), (-6.6, 590.14 - .28, S_ + 1.55, (0, -1, 0)), (6.86, 598, S_ + 1.6, (-1, 0, 0)))): DEC.append([f'post{(0, 3, 2, 10, 4, 5, 2, 6)[i]}', x, y, z, .46, .62, *n, rng.normal() * .04])
    for L in shops: x, y = inshop(L, 0, 1.6); decal('dirt', x, y, Ez(L[2]) + .072, 3.0)
    [decal('dirt', rng.uniform(-20, 18), rng.uniform(560, 588), S_ + .01, rng.uniform(2, 5)) for _ in range(16)]; [decal('leaves', rng.uniform(-20, 18), rng.uniform(560, 588), S_ + .012, rng.uniform(1.2, 2.4)) for _ in range(14)]
litter(); PL = trees()
# ---------------------------------------------------------------- bake
BUF = bytearray(); OUT = dict(chunks=[], inst=[], loose=LOOSE, doors=DOORS, items=ITEMS, spawns=SPAWN, lights=LIGHTS, fires=FIRES, points=PTS, triggers=TRIG, rooms=ROOMS, decals=DEC, layers=LAYERS)
def push(a, ty):
    while len(BUF) % 4: BUF.append(0)
    o = len(BUF); BUF.extend(np.ascontiguousarray(a).astype(ty).tobytes()); return o
def xform(P, N, t):
    x, y, z, yaw, s, pt_, rl = t; a, b, c = math.radians(yaw), math.radians(pt_), math.radians(rl); Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]); Ry = np.array([[math.cos(b), 0, -math.sin(b)], [0, 1, 0], [math.sin(b), 0, math.cos(b)]]); Rx = np.array([[1, 0, 0], [0, math.cos(c), -math.sin(c)], [0, math.sin(c), math.cos(c)]]); R_ = Rz @ Ry @ Rx; return P * s @ R_.T + [x, y, z], N @ R_.T
def qz(a, pad=1):
    """16-bit positions inside their own box"""
    lo, hi = a.min(0), a.max(0); e = np.maximum(hi - lo, 1e-6); q = np.round((a - lo) / e * 65535); return push(q, '<u2'), lo.tolist(), e.tolist()
def emit(g):
    """browser axes: x east, y up, z = -north"""
    P, N, U, C, Q, I = g; sw = lambda a: np.c_[a[:, 0], a[:, 2], -a[:, 1]]; big = len(P) > 65535; p, lo, e = qz(sw(P)); u, ulo, ue = qz(U); return dict(n=len(P), i=int(I.size), big=int(big), p=p, lo=lo, e=e, nr=push(np.round(sw(N) * 127), 'i1'), uv=u, ulo=ulo, ue=ue, c=push(C[:, :3] * 255 + .5, 'u1'), m=push(Q[:, :4] + .5, 'u1'), f=push(Q[:, 4].astype(int) & 0xffff, '<u2'), idx=push(I, '<u4' if big else '<u2'))
def cat(L): o = np.cumsum([0] + [len(g[0]) for g in L]); return tuple(np.concatenate([g[k] for g in L]) if k < 5 else np.concatenate([g[5] + o[i] for i, g in enumerate(L)]) for k in range(6))
def breach():
    from gen_town import wallbox, B; b = B(); wallbox(b, 0, -4, 0, 4, -.6, 2.6, 'BrickPaint', 'BrickPaint', .26); b.box(-.2, -4, 2.6, .2, 4, 2.72, 'Concrete'); b.save('town', 'Breach')
def simp_cars():
    """100k-triangle bodies down to something a browser likes"""
    src = sorted({n for n in INST if n.startswith('cars/')}); f = WEB + '/_cars'; todo = []
    for n in src: 
        for k, g in enumerate(mesh(n)):
            if g is not None and len(g[5]) > 5000: todo.append((n, k))
    b = [struct.pack('<i', len(todo))]
    for n, k in todo: P, N, U, C, Q, I = CACHE[n][k]; at = np.c_[N, C[:, :3], Q[:, 0:1] / 255., Q[:, 4:5] / 512.].astype('<f4'); b += [struct.pack('<iiii', len(P), len(I), at.shape[1], 1), np.array([9000 if k == 0 else 1200], '<u4').tobytes(), P.astype('<f4').tobytes(), at.tobytes(), np.array([.5] * 3 + [1.] * 3 + [2, 2], '<f4').tobytes(), np.zeros(len(P), '<u4').tobytes(), I.astype('<u4').tobytes()]
    open(f + 'i', 'wb').write(b''.join(b)); r = subprocess.run(['node', ROOT + '/Tools/web/simplify.mjs', f + 'i', f + 'o'], capture_output=True, text=True, cwd=ROOT); assert r.returncode == 0, r.stderr[-800:]; d = open(f + 'o', 'rb').read(); o = 0
    for n, k in todo: o += 4; c = struct.unpack_from('<i', d, o)[0]; o += 4; I = np.frombuffer(d, '<u4', c, o).reshape(-1, 3).astype(int); o += c * 4; g = CACHE[n][k]; u, j = np.unique(I, return_inverse=True); CACHE[n][k] = tuple(a[u] for a in g[:5]) + (j.reshape(-1, 3),); print(n, k, len(g[5]), '->', len(I), flush=True)
    os.remove(f + 'i'); os.remove(f + 'o')
def terrain():
    """fine near the route, coarse in the distance; colour = leaf litter, moss, rock, mud"""
    ys = np.r_[np.arange(-130, -20, 6), np.arange(-20, 618, 1.25), np.arange(618, 780, 6)]; us = np.r_[-190, -160, -135, -112, -92, -76, -62, -50, np.arange(-42, -14, 2.5), np.arange(-14, 14.1, 1.15), np.arange(16, 44, 2.5), 50, 60, 72, 86, 102, 122, 146, 175, 210, 250]; Yg, Ug = np.meshgrid(ys, us, indexing='ij'); X = cx(Yg) + Ug; Z = flat(X.ravel(), Yg.ravel()).reshape(X.shape); d1, d2 = np.gradient(np.stack([X, Yg, Z], -1), axis=(0, 1)); N = np.cross(d2, d1); N /= np.linalg.norm(N, axis=2, keepdims=True); N *= np.sign(N[..., 2:3]); slope = 1 - N[..., 2]; r = np.clip((slope - .26) * 5, 0, 1); n1 = fbm(X / 9, Yg / 9, 4, 31); near = np.exp(-np.maximum(np.abs(Ug) - 5, 0) / 3.4); mud = np.clip(near * 1.3 * (.4 + n1) + (np.abs(Yg - RIVER_Y + 5 * np.sin(X / 26)) < 13) * 1., 0, 1)
    for x0, y0, x1, y1, _ in PADS: q = np.maximum(np.maximum(x0 - X, X - x1), np.maximum(y0 - Yg, Yg - y1)); mud = np.maximum(mud, 1 - ss(-1, 3, q))
    town = ss(236, 246, Yg) * ss(450, 440, Yg) * ss(48, 40, np.abs(Ug)); mud = np.maximum(mud, town * .9); C = np.stack([np.clip(1.1 - n1, 0, 1), np.clip(n1 * 1.5 - .35, 0, 1), r, mud], -1).reshape(-1, 4); a, b = X.shape; i, j = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing='ij'); q = (i * b + j).ravel(); I = np.r_[np.c_[q, q + 1, q + b + 1], np.c_[q, q + b + 1, q + b]]; P = np.stack([X, Yg, Z], -1).reshape(-1, 3); sw = lambda v: np.c_[v[:, 0], v[:, 2], -v[:, 1]]; out = []
    rows = 40
    for s in range(0, a - 1, rows): e = min(s + rows, a - 1); sel = (np.repeat(np.arange(a - 1), b - 1) >= s) & (np.repeat(np.arange(a - 1), b - 1) < e); II = I[np.r_[sel, sel]]; u, jj = np.unique(II, return_inverse=True); _p, _lo, _e = qz(sw(P[u])); out.append(dict(n=len(u), i=int(II.size), p=_p, lo=_lo, e=_e, nr=push(np.round(sw(N.reshape(-1, 3)[u]) * 127), 'i1'), c=push(C[u] * 255 + .5, 'u1'), idx=push(jj, '<u4' if len(u) > 65535 else '<u2'), big=int(len(u) > 65535)))
    OUT['terrain'] = out; print('terrain', len(P), len(I)); return P, I
def road():
    out = []; tri = []
    def strip(y0, y1, hw, kind, step=1.5, dz=.0):
        ys = np.arange(y0, y1 + .01, step); us = np.linspace(-hw, hw, 9); V, U = [], []
        for y in ys:
            d, k = dirv(y); 
            for u in us: V.append([CX(y) + u * float(k), y - u * float(d), Ez(y) + dz - .025 * (u / hw) ** 2 * (kind == 0)]); U.append([u, y])
        V, U = np.array(V), np.array(U); n = len(us); i, j = np.meshgrid(np.arange(len(ys) - 1), np.arange(n - 1), indexing='ij'); q = (i * n + j).ravel(); I = np.r_[np.c_[q, q + 1, q + n + 1], np.c_[q, q + n + 1, q + n]]; tri.append(V[I]); out.append(dict(kind=kind, n=len(V), i=int(I.size), p=push(np.c_[V[:, 0], V[:, 2], -V[:, 1]], '<f4'), uv=push(U, '<f4'), idx=push(I, '<u2')))
    strip(-40, 240, 5.6, 0); strip(311, 446.2, 6.05, 1); strip(487, 558.4, 3.4, 2)
    for x0, y0, x1, y1, z, k in ((-60, 176, -5, 212, 3.3, 3), (-56, 212, 5, 239, 3.3, 3), (-24, 239, 24, 312, 3.29, 3), (-25, 558, 23, 606, 18, 3)): nx, ny = int((x1 - x0) / 3), int((y1 - y0) / 3); X, Y_ = np.meshgrid(np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1), indexing='ij'); V = np.c_[X.ravel(), Y_.ravel(), np.full(X.size, z)]; i, j = np.meshgrid(np.arange(nx), np.arange(ny), indexing='ij'); m = ny + 1; q = (i * m + j).ravel(); I = np.r_[np.c_[q, q + m, q + m + 1], np.c_[q, q + m + 1, q + 1]]; tri.append(V[I]); out.append(dict(kind=k, n=len(V), i=int(I.size), p=push(np.c_[V[:, 0], V[:, 2], -V[:, 1]], '<f4'), uv=push(V[:, :2], '<f4'), idx=push(I, '<u2')))
    OUT['road'] = out; return np.concatenate(tri)
def solids():
    """everything a body or a bullet can hit, as world triangles; thin litter is left out"""
    skip = ('Lantern', 'Wires', 'Cone', 'Trash', 'BottleCrate', 'Generator_'); L = []
    for n, x, y, z, yaw in SOLO:
        for g in mesh(n):
            if g is not None: P, _ = xform(g[0], g[1], (x, y, z, yaw, 1, 0, 0)); L.append(P[g[5]])
    for n, ts in INST.items():
        if any(k in n for k in skip): continue
        if n.startswith('cars/'):
            g = mesh(n)[0][0]; lo, hi = g.min(0), g.max(0); cab_ = g[g[:, 2] > lo[2] + (hi[2] - lo[2]) * .72]; bx = [(lo[0] + .05, lo[1] + .12, 0, hi[0] - .05, hi[1] - .12, lo[2] + (hi[2] - lo[2]) * .62), (*np.percentile(cab_, 3, 0)[:2], 0, *np.percentile(cab_, 97, 0)[:2], hi[2] - .03)]
            for t in ts:
                for x0, y0, z0, x1, y1, z1 in bx: V = np.array([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]); P, _ = xform(V, V, t); L.append(P[np.array([[4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])])
            continue
        for t in ts:
            for g in mesh(n):
                if g is not None: P, _ = xform(g[0], g[1], t); L.append(P[g[5]])
    return np.concatenate(L)
def navgrid(S):
    X0, Y0, X1, Y1, c = -64, -8, 36, 608, .5; nx, ny = int((X1 - X0) / c), int((Y1 - Y0) / c); gx = X0 + (np.arange(nx) + .5) * c; gy = Y0 + (np.arange(ny) + .5) * c; GX, GY = np.meshgrid(gx, gy); F = np.full(GX.shape, -999.); d = np.abs(GX - cx(GY)); z = E(GY)
    F = np.where((GY < 240) & (d < 5.2), z, F); 
    for x0, y0, x1, y1, lv in ((-24, 176, -5, 211.0, G), (-37.9, 186.1, -26.1, 203.9, G + .05), (-26, 176, -24, 211, G), (-38, 193.8, -25.8, 196, G + .05), (-39, 199.9, -37, 201.6, G), (-55.8, 182.2, -38.2, 211.9, G), (-66, 193, -55, 201.4, G), (-49, 211.8, -45, 213, G), (-51, 212.6, -42, 238, G), (-51, 226, 6, 239, G), (-14, 239, 14, 255.9, G), (-11.9, 256.1, 11.9, 296.9, G + .05), (-1.3, 255.5, 1.3, 256.5, G + .05), (-.7, 296.5, .7, 297.5, G + .05), (-13, 297.1, 13, 313, G), (-4, 445, 4, 488.2, 5.0), (-24.8, 558.2, 22.8, 605.8, S_), (-8.8, 590.2, 6.8, 601.8, S_ + .05), (-2.7, 556, 2.7, 560, S_), (22, 573.2, 36, 580.8, S_)): m = (GX > x0) & (GX < x1) & (GY > y0) & (GY < y1); F[m] = lv
    F = np.where((GY > 311) & (GY < 446) & (d < 5.9), z, F); F = np.where((GY > 487) & (GY < 558) & (d < 3.3), z, F); ax = (GX > 23.4); F = np.where(ax & (GY > 573) & (GY < 581), np.maximum(flat(GX.ravel(), GY.ravel()).reshape(GX.shape), 12), F)
    for L in shops: a = [inshop(L, u, v) for u in (-2.4, 2.4) for v in (-.3, 6.9)]; q = math.radians(L[6]); u = -(GX - L[4]) * math.sin(q) + (GY - L[5]) * math.cos(q); v = -((GX - L[4]) * math.cos(q) + (GY - L[5]) * math.sin(q)); m = (np.abs(u) < W_S[L[3]] / 2 - .1) & (v > -.8) & (v < 6.95); F[m] = Ez(L[2]) + .06
    for L in alleys: m = (np.abs(GY - L[2]) < 1.2) & ((GX - cx(GY)) * L[1] > 5) & ((GX - cx(GY)) * L[1] < 15); F[m] = z[m]
    # block cells crossed by solid triangles between knee and head height
    B_ = np.zeros(F.shape, bool); lo, hi = S.min(1), S.max(1); r = .24; ix0 = np.clip(((lo[:, 0] - r - X0) / c - .5).round().astype(int), 0, nx - 1); ix1 = np.clip(((hi[:, 0] + r - X0) / c - .5).round().astype(int), 0, nx - 1); iy0 = np.clip(((lo[:, 1] - r - Y0) / c - .5).round().astype(int), 0, ny - 1); iy1 = np.clip(((hi[:, 1] + r - Y0) / c - .5).round().astype(int), 0, ny - 1); inside = (hi[:, 0] > X0) & (lo[:, 0] < X1) & (hi[:, 1] > Y0) & (lo[:, 1] < Y1)
    for k in np.where(inside)[0]:
        a = F[iy0[k]:iy1[k] + 1, ix0[k]:ix1[k] + 1]; m = (a > -900) & (hi[k, 2] > a + .42) & (lo[k, 2] < a + 1.65)
        if not m.any(): continue
        if (ix1[k] - ix0[k]) * (iy1[k] - iy0[k]) > 3:                             # large triangle: test the slice at waist height properly
            jy, jx = np.where(m); 
            for y_, x_ in zip(jy, jx):
                zc = a[y_, x_] + .95; t = S[k]; q = np.array([gx[ix0[k] + x_], gy[iy0[k] + y_]]); 
                if not slab_hit(t, a[y_, x_] + .42, a[y_, x_] + 1.65, q, r + c * .25): m[y_, x_] = False
        B_[iy0[k]:iy1[k] + 1, ix0[k]:ix1[k] + 1] |= m
    OUT['nav'] = dict(x0=X0, y0=Y0, nx=nx, ny=ny, c=c, f=push(F, '<f4'), b=push(B_, 'u1')); print('nav', nx, ny, 'open', int(((F > -900) & ~B_).sum())); return F, B_
def slab_hit(t, z0, z1, q, r):
    P = list(t)                                                                   # clip the triangle to the height band, then 2d distance
    for s, h in ((1, z0), (-1, z1)):
        o = []
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]; da, db = s * (a[2] - h), s * (b[2] - h)
            if da >= 0: o.append(a)
            if da * db < 0: o.append(a + (b - a) * (da / (da - db)))
        P = o
        if not P: return False
    n = len(P); inside = n > 2; sg = 0
    for i in range(n):
        a, b = P[i][:2], P[(i + 1) % n][:2]; e = b - a; L = e @ e; u = 0 if L < 1e-9 else min(1, max(0, ((q - a) @ e) / L)); 
        if np.hypot(*(q - a - e * u)) < r: return True
        cr = e[0] * (q[1] - a[1]) - e[1] * (q[0] - a[0]); inside &= not (sg * cr < 0); sg = sg or np.sign(cr)
    return bool(inside)
if __name__ == '__main__':
    breach(); simp_cars(); buckets = {}
    small = {n for n, t in INST.items() if len(t) <= 2}
    for n, x, y, z, yaw in SOLO + [(n, *t[:4]) for n in small for t in INST[n]]:
        for k, g in enumerate(mesh(n)):
            if g is not None: P, N = xform(g[0], g[1], (x, y, z, yaw, 1, 0, 0)); buckets.setdefault((int((y if n[:4] != 'town' or 'Shop' in n else P[:, 1].mean()) // 32), k), []).append((P, N, *g[2:]))
    for (cy, k), L in sorted(buckets.items()): e = emit(cat(L)); e['glass'] = k; OUT['chunks'].append(e)
    names = sorted({n for n in INST if n not in small} | {l['mesh'] for l in LOOSE} | {d['mesh'] for d in DOORS} | {i['mesh'] for i in ITEMS if i['mesh']} | {'weapons/SM_Axe', 'weapons/SM_Pistol', 'weapons/SM_Shotgun', 'weapons/SM_Radio', 'weapons/SM_Molotov', 'fx/SM_Case', 'fx/SM_Stump', 'cars/SM_ArmyTruck', 'props/SM_Flashlight'})
    for n in names: OUT['inst'].append(dict(name=n, t=[[round(q, 3) for q in t] for t in INST.get(n, [])] if n not in small else [], g=[dict(emit(g), glass=k) for k, g in enumerate(mesh(n)) if g is not None]))
    S = solids(); print('solids', len(S)); road(); terrain(); F, B_ = navgrid(S); sw = np.stack([S[..., 0], S[..., 2], -S[..., 1]], -1)
    big = np.linalg.norm(np.cross(S[:, 1] - S[:, 0], S[:, 2] - S[:, 0]), axis=1) > 2e-4; _p, _lo, _e = qz(sw[big].reshape(-1, 3)); OUT['solid'] = dict(n=int(big.sum()), p=_p, lo=_lo, e=_e); OUT['plants'] = {k: dict(n=len(v), p=push(np.array(v).reshape(-1, 5), '<f4')) for k, v in PL.items()}
    json.dump(OUT, open(WEB + '/world.json', 'w'), ensure_ascii=False, separators=(',', ':')); open(WEB + '/world.bin', 'wb').write(BUF); print('missing slots', missing); print('chunks', len(OUT['chunks']), 'inst', len(OUT['inst']), 'solid tris', OUT['solid']['n'], 'MB', len(BUF) / 1e6, {k: len(v) for k, v in PL.items()})
    # reachability of the bot route on the grid
    from PIL import Image; im = np.zeros((*F.shape, 3), 'u1'); im[F > -900] = [60, 90, 60]; im[(F > -900) & B_] = [150, 60, 50]; Y0, X0 = -8, -64
    for n, p in PTS.items(): i, j = int((p[1] - Y0) / .5), int((p[0] - X0) / .5); (0 <= i < F.shape[0] and 0 <= j < F.shape[1]) and im.__setitem__((i, j), [255, 255, 0] if n[0] == 'r' else [80, 160, 255])
    Image.fromarray(np.concatenate([im[::-1][k * 308:(k + 1) * 308] for k in range(4)][::-1], 1)).resize((1600, 616), 0).save(ROOT + '/Saved/nav.png')
