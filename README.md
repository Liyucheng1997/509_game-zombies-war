# 三声 · THREE CLICKS

第一人称丧尸剧情游戏，跑在浏览器里（Three.js + WebGL2）。五章加一个尾声，三种抉择。

> 卡车司机老秦在车台里收到一个九岁女孩的声音。她说爸爸去镇上拿药了，每天晚上会按三下对讲机。

## 玩

**在线玩：<https://liyucheng1997.github.io/509_game-zombies-war/>**（首次要下载约 100 MB，请用电脑上的 Chrome / Edge）

想离线玩，克隆下来后先构建一次（需要 Node.js）：

```powershell
npm install
npx vite build
```

然后双击 **`开始游戏.bat`**，或直接用 Chrome / Edge 打开 `dist/index.html`。之后不用联网。载入约 15 秒，建议戴耳机、关灯。

| 键 | 作用 | 键 | 作用 |
|---|---|---|---|
| WASD | 走动 | 左键 | 挥斧 / 开枪 / 扔 |
| Shift | 跑 | 右键 | 瞄准 |
| C | 蹲下 / 站起（蹲着丧尸听不见） | R | 换弹 |
| E | 互动，被抓住时连按挣脱 | V | 推开 |
| F | 手电筒 | H | 包扎 |
| 1–4 / 滚轮 | 换武器 | Esc | 暂停 |

也支持手柄。画质、亮度、灵敏度在“设置”里。进度自动保存在浏览器里。

## 改

```powershell
npm run dev      # http://localhost:5509
npx vite build   # 生成 dist/
```

- `src/`：游戏代码。`story.js` 剧情，`player.js` 手感与武器，`zombie.js` 丧尸 AI，`world.js` 场景与天气，`render.js` / `shade.js` / `mats.js` 画面
- `Tools/`：美术管线（人体雕刻、布料模拟、AI 绘制投影到贴图、场景生成、音效配乐合成、配音）。成果打包进 `public/a/`。中间素材（`Art/`，约 3 GB）不在仓库里，所以管线脚本不能直接重跑
- `Tools/shoot.mjs`：无头浏览器截图与自动通关，例如 `node Tools/shoot.mjs "test=play&ch=1&fast&god" Saved/shots/ 脚本.js`

## 素材来源

- 人体底模的拓扑取自 Epic MetaHuman 模板，再雕刻改造。角色网格只作为本游戏的一部分提供，**请不要单独提取转发**；要商用请先核对 [Epic 当前的许可](https://www.metahuman.com/license)
- 墙面、泥地、木纹等扫描贴图来自 [Poly Haven](https://polyhaven.com/license)（CC0）
- 角色外观、招牌、海报由本机的图像模型绘制；音效与配乐由程序合成；配音用微软 edge-tts 生成
