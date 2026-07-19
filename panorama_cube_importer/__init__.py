import math
from pathlib import Path

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, StringProperty
from bpy_extras.io_utils import ImportHelper

from .core import FACE_KEYS, PanoramaFileError, discover_faces


FACE_LABELS = {
    "f": "Front",
    "b": "Back",
    "l": "Left",
    "r": "Right",
    "u": "Up",
    "d": "Down",
}

FACE_ITEMS = (
    ("f", "前面 (pano_f)", "调整前面贴图"),
    ("b", "后面 (pano_b)", "调整后面贴图"),
    ("l", "左面 (pano_l)", "调整左面贴图"),
    ("r", "右面 (pano_r)", "调整右面贴图"),
    ("u", "上面 (pano_u)", "调整顶面贴图"),
    ("d", "下面 (pano_d)", "调整底面贴图"),
)


class PANORAMA_Preferences(bpy.types.AddonPreferences):
    bl_idname = __package__

    def draw(self, context):
        layout = self.layout

        box = layout.box()
        box.label(text="中文说明", icon="INFO")
        column = box.column(align=True)
        column.label(text="从 pano_f / b / l / r / u / d 六张正方形图片，一键创建可离线查看的内视全景盒。")
        column.label(text="自动创建六面材质、中心摄像机和专属集合，并按照图片所在文件夹命名。")
        column.label(text="侧边栏支持单面旋转、镜像、重置、交换图片位置，以及显示全景盒名称。")

        box = layout.box()
        box.label(text="English Description", icon="INFO")
        column = box.column(align=True)
        column.label(text="Creates an offline panorama cube from six square pano_f / b / l / r / u / d images.")
        column.label(text="Automatically creates six materials, a center camera, and a folder-named collection.")
        column.label(text="Sidebar tools rotate, mirror, reset, or swap individual faces and show the cube name.")


def _face_geometry(half_size):
    """Coordinates and UVs for inward-facing faces in f/b/l/r/u/d order."""

    s = half_size
    geometry = {
        # Front is -Y. UV orientation is defined as viewed from the origin.
        "f": [((-s, -s, -s), (0, 0)), ((-s, -s, s), (0, 1)),
              ((s, -s, s), (1, 1)), ((s, -s, -s), (1, 0))],
        "b": [((s, s, -s), (0, 0)), ((s, s, s), (0, 1)),
              ((-s, s, s), (1, 1)), ((-s, s, -s), (1, 0))],
        # With front at -Y and up at +Z, viewer-left is +X and viewer-right is -X.
        "l": [((s, -s, -s), (0, 0)), ((s, -s, s), (0, 1)),
              ((s, s, s), (1, 1)), ((s, s, -s), (1, 0))],
        "r": [((-s, s, -s), (0, 0)), ((-s, s, s), (0, 1)),
              ((-s, -s, s), (1, 1)), ((-s, -s, -s), (1, 0))],
        # Top/bottom follow the common web cubemap convention: the top of
        # each image points toward the back (+Y) when viewed from the origin.
        "u": [((-s, -s, s), (0, 0)), ((-s, s, s), (0, 1)),
              ((s, s, s), (1, 1)), ((s, -s, s), (1, 0))],
        "d": [((-s, s, -s), (0, 0)), ((-s, -s, -s), (0, 1)),
              ((s, -s, -s), (1, 1)), ((s, s, -s), (1, 0))],
    }
    # The polygons face inward. Flip U so every source image is read correctly
    # from the center of the cube instead of appearing horizontally mirrored.
    return {
        key: [(coordinate, (1.0 - uv[0], uv[1])) for coordinate, uv in face]
        for key, face in geometry.items()
    }


def _load_images(face_paths, pack_images):
    images = {}
    expected_size = None
    for key in FACE_KEYS:
        image = bpy.data.images.load(str(face_paths[key]), check_existing=True)
        size = tuple(image.size)
        if size[0] <= 0 or size[1] <= 0:
            raise PanoramaFileError(f"无法读取图片：{face_paths[key].name}")
        if size[0] != size[1]:
            raise PanoramaFileError(f"图片不是正方形：{face_paths[key].name} ({size[0]}×{size[1]})")
        if expected_size is None:
            expected_size = size
        elif size != expected_size:
            raise PanoramaFileError(
                f"六张图片尺寸必须一致：{face_paths[key].name} 为 {size[0]}×{size[1]}，"
                f"期望 {expected_size[0]}×{expected_size[1]}"
            )
        if pack_images and not image.packed_file:
            image.pack()
        images[key] = image
    return images


def _make_material(key, image):
    material = bpy.data.materials.new(name=f"Pano_{FACE_LABELS[key]}")
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    emission = nodes.new("ShaderNodeEmission")
    texture = nodes.new("ShaderNodeTexImage")
    texture.image = image
    texture.interpolation = "Linear"
    material.node_tree.links.new(texture.outputs["Color"], emission.inputs["Color"])
    material.node_tree.links.new(emission.outputs["Emission"], output.inputs["Surface"])
    return material


def _create_cube(images, size, name, target_collection):
    geometry = _face_geometry(size / 2.0)
    vertices = []
    faces = []
    face_uvs = []
    for key in FACE_KEYS:
        start = len(vertices)
        vertices.extend(item[0] for item in geometry[key])
        face_uvs.append([item[1] for item in geometry[key]])
        faces.append(tuple(range(start, start + 4)))

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    uv_layer = mesh.uv_layers.new(name="PanoramaUV")

    obj = bpy.data.objects.new(name, mesh)
    target_collection.objects.link(obj)
    for index, key in enumerate(FACE_KEYS):
        obj.data.materials.append(_make_material(key, images[key]))
        polygon = mesh.polygons[index]
        polygon.material_index = index
        for loop_index, uv in zip(polygon.loop_indices, face_uvs[index]):
            uv_layer.data[loop_index].uv = uv

    obj["panorama_source"] = str(Path(images["f"].filepath).parent)
    obj["panorama_face_order"] = "f,b,l,r,u,d"
    return obj


def _create_camera(context, size, name, target_collection):
    camera_data = bpy.data.cameras.new(name)
    camera_data.type = "PERSP"
    camera_data.angle = math.radians(90.0)
    camera_data.clip_start = max(0.001, size / 10000.0)
    camera_data.clip_end = size * 2.0
    camera = bpy.data.objects.new(name, camera_data)
    target_collection.objects.link(camera)
    camera.location = (0.0, 0.0, 0.0)
    # Blender cameras look down local -Z with local +Y as image-up.
    # This aims forward at world -Y while keeping the image upright at world +Z.
    camera.rotation_euler = (
        math.radians(90.0),
        0.0,
        math.radians(180.0),
    )
    context.scene.camera = camera
    return camera


def _is_panorama_cube(obj):
    return bool(
        obj
        and obj.type == "MESH"
        and obj.get("panorama_face_order")
        and obj.data.uv_layers
    )


def _find_panorama_cube(context):
    """Find the cube selected directly, beside the active camera, or last imported."""

    active = context.active_object
    if _is_panorama_cube(active):
        return active

    if active:
        for collection in active.users_collection:
            for obj in collection.objects:
                if _is_panorama_cube(obj):
                    return obj

    last_name = context.scene.get("panorama_last_cube", "")
    last_cube = context.scene.objects.get(last_name) if last_name else None
    if _is_panorama_cube(last_cube):
        return last_cube

    cubes = [obj for obj in context.scene.objects if _is_panorama_cube(obj)]
    return cubes[0] if len(cubes) == 1 else None


def _transform_uv(uv, action):
    u, v = uv
    if action == "ROTATE_CCW":
        return 1.0 - v, u
    if action == "ROTATE_CW":
        return v, 1.0 - u
    if action == "FLIP_HORIZONTAL":
        return 1.0 - u, v
    if action == "FLIP_VERTICAL":
        return u, 1.0 - v
    return u, v


class PANORAMA_OT_transform_face(bpy.types.Operator):
    bl_idname = "panorama.transform_face"
    bl_label = "调整单面贴图"
    bl_description = "只调整所选方向的贴图，不修改原始图片"
    bl_options = {"REGISTER", "UNDO"}

    face_key: EnumProperty(items=FACE_ITEMS)
    action: EnumProperty(
        items=(
            ("ROTATE_CCW", "左转 90°", "将当前面逆时针旋转 90 度"),
            ("ROTATE_CW", "右转 90°", "将当前面顺时针旋转 90 度"),
            ("FLIP_HORIZONTAL", "左右镜像", "水平翻转当前面"),
            ("FLIP_VERTICAL", "上下镜像", "垂直翻转当前面"),
            ("RESET", "重置", "恢复当前面的默认导入方向"),
        )
    )

    def execute(self, context):
        cube = _find_panorama_cube(context)
        if not cube:
            self.report({"ERROR"}, "请先选择一个全景盒或其同集合摄像机")
            return {"CANCELLED"}

        face_order = cube.get("panorama_face_order", "f,b,l,r,u,d").split(",")
        if self.face_key not in face_order:
            self.report({"ERROR"}, "当前对象缺少该全景面")
            return {"CANCELLED"}

        polygon = cube.data.polygons[face_order.index(self.face_key)]
        uv_layer = cube.data.uv_layers.get("PanoramaUV") or cube.data.uv_layers.active
        if not uv_layer:
            self.report({"ERROR"}, "当前全景盒没有 UV 数据")
            return {"CANCELLED"}

        if self.action == "RESET":
            reset_uvs = [item[1] for item in _face_geometry(1.0)[self.face_key]]
            for loop_index, uv in zip(polygon.loop_indices, reset_uvs):
                uv_layer.data[loop_index].uv = uv
        else:
            for loop_index in polygon.loop_indices:
                current_uv = tuple(uv_layer.data[loop_index].uv)
                uv_layer.data[loop_index].uv = _transform_uv(current_uv, self.action)

        cube.data.update()
        context.scene["panorama_last_cube"] = cube.name
        self.report({"INFO"}, f"已调整 {dict((item[0], item[1]) for item in FACE_ITEMS)[self.face_key]}")
        return {"FINISHED"}


class PANORAMA_OT_swap_faces(bpy.types.Operator):
    bl_idname = "panorama.swap_faces"
    bl_label = "交换两张图片位置"
    bl_description = "交换两张全景图片所在的立方体面，保留各自的旋转和镜像调整"
    bl_options = {"REGISTER", "UNDO"}

    face_a: EnumProperty(items=FACE_ITEMS)
    face_b: EnumProperty(items=FACE_ITEMS)

    def execute(self, context):
        cube = _find_panorama_cube(context)
        if not cube:
            self.report({"ERROR"}, "请先选择一个全景盒或其同集合摄像机")
            return {"CANCELLED"}
        if self.face_a == self.face_b:
            self.report({"ERROR"}, "请选择两张不同的图片")
            return {"CANCELLED"}

        face_order = cube.get("panorama_face_order", "f,b,l,r,u,d").split(",")
        if self.face_a not in face_order or self.face_b not in face_order:
            self.report({"ERROR"}, "当前全景盒缺少要交换的图片")
            return {"CANCELLED"}

        index_a = face_order.index(self.face_a)
        index_b = face_order.index(self.face_b)
        polygon_a = cube.data.polygons[index_a]
        polygon_b = cube.data.polygons[index_b]
        uv_layer = cube.data.uv_layers.get("PanoramaUV") or cube.data.uv_layers.active
        if not uv_layer:
            self.report({"ERROR"}, "当前全景盒没有 UV 数据")
            return {"CANCELLED"}

        uvs_a = [tuple(uv_layer.data[index].uv) for index in polygon_a.loop_indices]
        uvs_b = [tuple(uv_layer.data[index].uv) for index in polygon_b.loop_indices]
        for loop_index, uv in zip(polygon_a.loop_indices, uvs_b):
            uv_layer.data[loop_index].uv = uv
        for loop_index, uv in zip(polygon_b.loop_indices, uvs_a):
            uv_layer.data[loop_index].uv = uv

        polygon_a.material_index, polygon_b.material_index = (
            polygon_b.material_index,
            polygon_a.material_index,
        )
        face_order[index_a], face_order[index_b] = face_order[index_b], face_order[index_a]
        cube["panorama_face_order"] = ",".join(face_order)
        cube.data.update()
        context.scene["panorama_last_cube"] = cube.name
        self.report({"INFO"}, "两张全景图片的位置已交换")
        return {"FINISHED"}


class PANORAMA_OT_import_cube(bpy.types.Operator, ImportHelper):
    bl_idname = "panorama.import_cube"
    bl_label = "选择一张六面图并创建全景盒"
    bl_description = "选择 pano_f/b/l/r/u/d 中任意一张，自动导入完整六面图"
    bl_options = {"REGISTER", "UNDO"}

    filename_ext = ".jpg"
    filter_glob: StringProperty(default="*.jpg;*.jpeg;*.png", options={"HIDDEN"})
    size: FloatProperty(name="盒子尺寸", default=20.0, min=0.1, soft_max=1000.0)
    pack_images: BoolProperty(
        name="将图片打包进 .blend",
        description="保存 blend 文件后无需保留外部图片",
        default=True,
    )

    def execute(self, context):
        try:
            face_paths = discover_faces(self.filepath)
            images = _load_images(face_paths, self.pack_images)
            source_folder = Path(self.filepath).parent
            folder_name = source_folder.name.strip() or "全景"
            panorama_collection = bpy.data.collections.new(folder_name)
            context.scene.collection.children.link(panorama_collection)
            cube = _create_cube(
                images,
                self.size,
                f"{folder_name}_全景盒",
                panorama_collection,
            )
            camera = _create_camera(
                context,
                self.size,
                f"{folder_name}_摄像机",
                panorama_collection,
            )
            context.scene["panorama_last_cube"] = cube.name
        except (PanoramaFileError, OSError, RuntimeError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}

        bpy.ops.object.select_all(action="DESELECT")
        cube.select_set(True)
        context.view_layer.objects.active = cube

        # ImportHelper executes from the file browser, so locate the user's 3D
        # view explicitly before switching it to material preview and camera view.
        if context.screen:
            for area in context.screen.areas:
                if area.type != "VIEW_3D":
                    continue
                area.spaces.active.shading.type = "MATERIAL"
                region = next((item for item in area.regions if item.type == "WINDOW"), None)
                if region:
                    try:
                        with context.temp_override(area=area, region=region):
                            bpy.ops.view3d.view_camera()
                    except RuntimeError:
                        pass
                break

        self.report({"INFO"}, "全景盒创建完成；已进入中心相机视图")
        return {"FINISHED"}

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "size")
        layout.prop(self, "pack_images")


class PANORAMA_PT_panel(bpy.types.Panel):
    bl_label = "六面全景盒"
    bl_idname = "PANORAMA_PT_cube_importer"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "全景盒"

    def draw(self, context):
        layout = self.layout
        layout.label(text="支持 pano_f/b/l/r/u/d")
        layout.label(text="格式：JPG / JPEG / PNG")
        layout.operator(PANORAMA_OT_import_cube.bl_idname, icon="IMAGE_DATA")

        layout.separator()
        box = layout.box()
        box.label(text="单面贴图校正", icon="IMAGE_DATA")
        cube = _find_panorama_cube(context)
        if cube:
            box.label(text=f"当前：{cube.name}")
            box.prop(cube, "show_name", text="显示全景盒名称")
        else:
            box.label(text="请先选择全景盒", icon="INFO")
        box.prop(context.scene, "panorama_adjust_face", text="选择图片")

        face_key = context.scene.panorama_adjust_face
        row = box.row(align=True)
        operator = row.operator(PANORAMA_OT_transform_face.bl_idname, text="左转 90°")
        operator.face_key = face_key
        operator.action = "ROTATE_CCW"
        operator = row.operator(PANORAMA_OT_transform_face.bl_idname, text="右转 90°")
        operator.face_key = face_key
        operator.action = "ROTATE_CW"

        row = box.row(align=True)
        operator = row.operator(PANORAMA_OT_transform_face.bl_idname, text="左右镜像")
        operator.face_key = face_key
        operator.action = "FLIP_HORIZONTAL"
        operator = row.operator(PANORAMA_OT_transform_face.bl_idname, text="上下镜像")
        operator.face_key = face_key
        operator.action = "FLIP_VERTICAL"

        operator = box.operator(PANORAMA_OT_transform_face.bl_idname, text="重置当前面", icon="FILE_REFRESH")
        operator.face_key = face_key
        operator.action = "RESET"

        box.separator()
        box.label(text="图片位置不对时：")
        box.prop(context.scene, "panorama_swap_face", text="与此图片交换")
        operator = box.operator(PANORAMA_OT_swap_faces.bl_idname, text="交换两张图片位置", icon="UV_SYNC_SELECT")
        operator.face_a = face_key
        operator.face_b = context.scene.panorama_swap_face


CLASSES = (
    PANORAMA_Preferences,
    PANORAMA_OT_transform_face,
    PANORAMA_OT_swap_faces,
    PANORAMA_OT_import_cube,
    PANORAMA_PT_panel,
)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.panorama_adjust_face = EnumProperty(
        name="选择图片",
        items=FACE_ITEMS,
        default="f",
    )
    bpy.types.Scene.panorama_swap_face = EnumProperty(
        name="交换目标",
        items=FACE_ITEMS,
        default="r",
    )


def unregister():
    del bpy.types.Scene.panorama_swap_face
    del bpy.types.Scene.panorama_adjust_face
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
