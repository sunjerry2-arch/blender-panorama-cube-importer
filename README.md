# Blender Panorama Cube Importer / Blender 六面全景盒导入器

适用于 Blender 5.0 的六面全景盒导入扩展。选择任意一张按规则命名的全景图片，插件会自动查找同一文件夹中的六个面，并创建可在本地自由查看的全景盒、中心摄像机和独立集合。

A Blender 5.0 extension that turns six named cubemap images into a ready-to-view local panorama cube. Select any one face image and the extension finds the remaining faces, builds the inward-facing cube, creates a centered camera, and organizes everything in one collection.

## 下载 / Download

[下载 Blender 5.0 安装包 v1.2.5 / Download the Blender 5.0 package v1.2.5](https://github.com/sunjerry2-arch/blender-panorama-cube-importer/raw/main/panorama_cube_importer-1.2.5.zip)

## 中文说明

### 主要功能

- 选择六面图中的任意一张，一键创建全景盒。
- 自动识别同一文件夹内的 `pano_f`、`pano_b`、`pano_l`、`pano_r`、`pano_u`、`pano_d`。
- 支持 JPG、JPEG 和 PNG，自动检查六张图片是否齐全及尺寸是否一致。
- 自动创建内向贴图的立方体、中心摄像机和独立集合。
- 集合、全景盒和摄像机自动使用图片所在文件夹的名称。
- 可选择将图片打包进 `.blend`，方便离线保存和移动工程。
- 侧边栏可以对单个面左转、右转、左右镜像、上下镜像、重置，或交换两张图片的位置。
- 侧边栏可直接勾选“显示全景盒名称”，不必再去对象属性里寻找开关。

### 图片命名

| 文件名后缀 | 含义 |
| --- | --- |
| `pano_f` | 前面 Front |
| `pano_b` | 后面 Back |
| `pano_l` | 左面 Left |
| `pano_r` | 右面 Right |
| `pano_u` | 上面 Up |
| `pano_d` | 下面 Down |

例如：`pano_f.jpg`、`pano_b.jpg`、`pano_l.jpg`、`pano_r.jpg`、`pano_u.jpg`、`pano_d.jpg`。

### 安装方法

1. 下载 `panorama_cube_importer-1.2.5.zip`，不要解压。
2. 在 Blender 5.0 打开“编辑 → 偏好设置 → 获取扩展”。
3. 点击右上角菜单，选择“从磁盘安装”。
4. 选择下载的 ZIP 并完成安装。
5. 在 3D 视图按 `N`，打开“全景盒”侧边栏。

更新旧版时，可以先关闭旧扩展，再用新版 ZIP 从磁盘安装；如果界面仍显示旧版本，重启一次 Blender。

### 使用方法

1. 把六张全景图放在同一个文件夹，并按上述规则命名。
2. 在“全景盒”侧边栏点击导入按钮，选择六张图中的任意一张。
3. 插件会自动创建全景盒、中心摄像机和以文件夹命名的集合。
4. 如果来源网站的某个面方向特殊，可在“单面贴图校正”中选择该面并旋转或镜像；如果两个面位置对调，可直接使用“交换两张图片位置”。

## English

### Features

- Build a complete panorama cube by selecting any one of the six face images.
- Automatically discovers `pano_f`, `pano_b`, `pano_l`, `pano_r`, `pano_u`, and `pano_d` in the same folder.
- Supports JPG, JPEG, and PNG and validates that all six square images have matching dimensions.
- Creates an inward-facing textured cube, a centered camera, and a dedicated collection.
- Names the collection, cube, and camera from the source folder.
- Optionally packs the images into the `.blend` file for offline use.
- Provides per-face 90-degree rotation, horizontal/vertical mirroring, reset, and face-position swapping controls.
- Includes a sidebar checkbox for showing the panorama cube name directly in the viewport.

### Installation

1. Download `panorama_cube_importer-1.2.5.zip` without extracting it.
2. In Blender 5.0, open **Edit → Preferences → Get Extensions**.
3. Open the top-right menu and choose **Install from Disk**.
4. Select the downloaded ZIP and complete the installation.
5. Press `N` in the 3D Viewport and open the **Panorama Cube / 全景盒** sidebar tab.

### Usage

Place all six images in one folder using the required names, select any one of them from the sidebar importer, and the extension will assemble the panorama automatically. If a source uses a different cubemap convention, use the per-face correction buttons or swap two face positions without rebuilding the cube.

## 项目结构 / Project structure

- `panorama_cube_importer/` — Blender 扩展源码 / Blender extension source
- `tests/` — 不依赖 Blender 的核心逻辑测试 / Blender-independent core tests
- `panorama_cube_importer-1.2.5.zip` — 可直接安装的发布包 / installable release package

运行测试 / Run tests:

```bash
python -m unittest discover -s tests -v
```

## 许可证 / License

本项目使用 [GNU General Public License v3.0 or later](LICENSE)。你可以使用、研究、修改和再发布本插件；发布修改版或衍生版时，需要继续遵守 GPL 的源码开放和同许可证要求。

This project is licensed under the [GNU General Public License v3.0 or later](LICENSE). You may use, study, modify, and redistribute it under the terms of the GPL.
