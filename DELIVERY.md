# DELIVERY · #23839 Tide 气球膨胀

## 本次 Colab T4 交付

可编辑 Cloth 内压＋细分模拟，保留动画曲线和原生修改器，不烘焙、不 Apply；正常/关闭内压/减量三组测试均实际执行。

- 原生文件：[可编辑 Blender 工程](Tide.blend)。Blender 4.5.3 LTS；GPU 渲染真实使用 Tesla T4（驱动 580.82.07），不是本机 CPU 预览。
- [复验说明](AC.md)、[来源与授权](RIGHTS.md)、[原题](Original.md)、[可复现 Notebook](23839-Replay.ipynb)。Reproduce / Verify 目录包含对应真实渲染包的源代码和检查脚本。
- [原始结构/渲染回执](Delivery.json)，[SHA 与图像尺寸回执](Receipt.json)，[复验汇总](Verified.json)，[GPU 设备日志](Evidence/render-device.json)，[GPU 原始采样](Evidence/finish-gpu.csv)。
- 对应原私人归档 ZIP SHA-256：65553f99005d99b01974006d54feb5d442630c0136e4a859ae5716e057444187；工程原件 SHA-256：b02bd21eaf1741df98fdf0efcebb7e18336de8d3825b400d447cc96c9179bf8a。清单 35 文件全部独立重新读取 SHA-256 和字节数核对匹配。
- 实际采样 323，GPU 峰值利用率 99%。经视觉亲验放行整理发布；不代表平台已提交、买方验收或回款。

## 正式渲染截图

- [01-rest.png](Evidence/01-rest.png)
- [02-inflating.png](Evidence/02-inflating.png)
- [03-full.png](Evidence/03-full.png)

- [真实 96 帧动画原件](Evidence/Inflation.mp4)（1080×1080 / H264 / 4秒，无音轨；逐帧解码已实际核验）。

## 复现与边界

使用合法安装的 Blender 4.5.3 LTS 打开原生工程。不应用修改器，静态场景可直接切换相机；动态项目从第1帧顺序播放，不直接跳转末帧。阅读复验说明中的完整条件。另可用所附 Notebook 在具备 T4 的授权环境复跑，按所需正常资源运行。所有原图和原生工程字节不改；保留公开候选原始 GPU/验证日志。

本次公开发布对文本、Notebook、渲染图元数据及解压后的 Blender 二进制字符串执行密钥、个人标识及本机路径扫描；未发现高置信命中。图像 File 元数据为 Colab 临时运行目录（不含个人 Windows 路径或身份），保留以证明来源。编译/运行资源并非本仓可转授权；请按来源授权说明使用。
