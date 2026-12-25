# The Under-ground：渲染说明

代码和材料都在这个分支里，不用再下别的场景。540p、30fps，186 个镜头，约 49 分半钟。

## 1. 拿代码

需要 Linux x64、`git`、`python3`、`curl`、`xz`，不用 root。取包约占 20GB 硬盘（文件和 git 各存一份）。

```bash
git clone --depth 1 -b data https://github.com/ZhaogangSu/cc_visuals
```

```bash
cd cc_visuals
```

Blender 5.3.1 和 ffmpeg 没有的话，第一次运行会自动下载。尽量用有显卡的机器。

## 2. 先试（每镜只渲一帧）

```bash
bash cluster/run.sh --test
```

第一次会自动下载 Blender 5.3.1（约 400MB）。跑完：

- 打开 `cluster/out/test_540/index.html`，全片每一镜一张图，一眼看完好坏；
- 屏幕上报最慢的镜、每镜每帧几秒、占多少显存、在你这台机器上全片大约要几小时。

## 3. 先看一遍粗版

小画面、低画质、一秒 15 张，但全片完整，有声音有字幕。理论上比正式版快二十到四十倍，先看整部戏对不对：

```bash
bash cluster/run.sh --draft
```

成片在 `cluster/out/The_Under-ground_270_half.mp4`，各场在 `cluster/out/scenes/`，渲完一场出一场。想先知道要多久：`bash cluster/run.sh --draft --test`。粗版另存一份，不影响正式版。

## 4. 正式渲

也可以先渲正式版的一半帧（一秒15张），这一半以后不会白渲：

```bash
bash cluster/run.sh --half
```

满意了补齐另一半，出正式版：

```bash
bash cluster/run.sh
```

- 每渲完一场就出那一场的片子：`cluster/out/scenes/05_540.mp4`，不用等全片。
- 全片在 `cluster/out/The_Under-ground_540.mp4`（带字幕）和 `…_540_nosubs.mp4`（不带）。
- **随时可以 Ctrl-C，断电也不怕**，再跑同一条命令就接着来，渲好的帧不会重渲。
- 想关掉终端也继续跑：

```bash
nohup bash cluster/run.sh > render.log 2>&1 &
```

## 5. 常用改法

只渲某几场、某一镜：

```bash
bash cluster/run.sh 05 07-02
```

1080p：

```bash
bash cluster/run.sh --res 1080
```

画质（每个像素采样几次；540p 默认显卡 256、CPU 32）：

```bash
bash cluster/run.sh --spp 512
```

只用第 0、2 张卡：

```bash
bash cluster/run.sh --gpus 0,2
```

不用显卡，只用 CPU：

```bash
bash cluster/run.sh --cpu
```

硬盘不够，帧存成 JPEG（只要十分之一，颜色细节略差）。正常存的是 16 位 PNG，留足调色余地，540p 全片约 240GB：

```bash
bash cluster/run.sh --jpg
```

**改了画质或场景，已经渲好的帧不会自动重来。** 要重渲哪一镜，就删掉它的文件夹再跑，例如：

```bash
rm -r cluster/out/540/05-03
```

## 6. 好几台机器一起渲

**有共享盘**：在每台机器上进同一个目录，跑同一条命令就行。它们自己分活，不会重复；哪台死了，它手上的活 5 分钟后别的机器会接过去。

**没有共享盘**：每台各自做第 1 步，然后手动分份。8 台就是：

```bash
bash cluster/run.sh --part 1/8
```

第二台写 `--part 2/8`，依此类推。都跑完以后，把各台的帧拷到其中一台（每台跑一次）：

```bash
rsync -a cluster/out/540/ 用户名@主机器:film的路径/cluster/out/540/
```

再在那一台上出片：

```bash
bash cluster/run.sh
```

## 7. 出问题时

- **看缺哪些帧、有没有坏帧**：

```bash
python3 cluster/lib/check_frames.py --res 540
```

- 某一镜出错不会让整个停下，最后会列出来。每一镜的详细记录在 `cluster/work/logs/`，把对应那份发给我们。
- 显存不够会自动把贴图降一档再试，再不行这一镜改用 CPU，屏幕上会写明是哪几镜。
- 明明有显卡却说没认到：先看驱动（`nvidia-smi` 或 `rocminfo` 能不能跑）。Blender 5.3 对显卡驱动的新旧有要求，太旧就认不出来。
- 已有自己的 Blender 5.3：`BLENDER=/路径/blender bash cluster/run.sh`。
- 只想重新出片，不渲染：

```bash
bash cluster/assemble.sh 540
```

## 目录

| 哪里 | 是什么 |
|---|---|
| `film_parts/s06/cluster/` | 每一场的场景、镜头脚本，一台机器一间，互不影响 |
| `cluster/audio/` `cluster/music/` `cluster/subs/` | 各场音效、配乐、字幕 |
| `cluster/out/540/05-03/` | 渲出来的帧 |
| `cluster/out/scenes/` `cluster/out/*.mp4` | 各场和全片 |
| `cluster/work/` | 记录和中间文件，可以整个删掉重来（不影响渲好的帧） |

---

# English, short version

Clone the `data` branch, then:

```bash
bash cluster/run.sh --test    # one frame per take, contact page, time estimate
```

```bash
bash cluster/run.sh --half    # odd frames only, whole film at 15 pictures a second
```

```bash
bash cluster/run.sh           # everything that is missing, then the finished film
```

Every graphics card gets its own Blender process (OptiX, CUDA, HIP, oneAPI, Metal), or the CPU is split into the number of processes that measures fastest. Stop and rerun at any time. Several machines on one shared disk: run the same command on each. No shared disk: `--part 1/8`, then copy `cluster/out/<res>/` together. `bash cluster/run.sh --help` lists every option.
