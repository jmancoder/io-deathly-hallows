import logging

import bpy
from mathutils import Matrix
import numpy as np
import numpy.typing as npt

from . import asset_reader

logger = logging.getLogger(__package__)


def _convert_matrix(dx_matrix: asset_reader.DXMatrix) -> Matrix:
    return Matrix(dx_matrix).transposed()


def import_tex(tex_data: asset_reader.Texture) -> bpy.types.Image:
    img = bpy.data.images.get(tex_data.name)
    if img is None:
        if tex_data.data_path is None:
            # Create white placeholder image
            img = bpy.data.images.new(tex_data.name, 1, 1, alpha=True)
            img.generated_color = [1.0, 1.0, 1.0, 1.0]
        else:
            img = bpy.data.images.load(str(tex_data.data_path))
            img.name = tex_data.name
    return img


def _create_gfx_world_group() -> bpy.types.ShaderNodeTree:
    group = bpy.data.node_groups.new(name="gfx_world", type="ShaderNodeTree")
    group.interface.new_socket(
        name="t_colour", in_out="INPUT", socket_type="NodeSocketColor"
    )
    socket = group.interface.new_socket(
        name="t_colour_alpha", in_out="INPUT", socket_type="NodeSocketFloat"
    )
    socket.default_value = 1.0
    socket.min_value = 0.0
    socket.max_value = 1.0
    group.interface.new_socket(
        name="t_normal", in_out="INPUT", socket_type="NodeSocketColor"
    )
    group.interface.new_socket(
        name="t_spec", in_out="INPUT", socket_type="NodeSocketColor"
    )
    group.interface.new_socket(
        name="t_detail", in_out="INPUT", socket_type="NodeSocketColor"
    )
    group.interface.new_socket(
        name="t_mask", in_out="INPUT", socket_type="NodeSocketColor"
    )
    group.interface.new_socket(
        name="BSDF", in_out="OUTPUT", socket_type="NodeSocketShader"
    )

    nodes = group.nodes
    links = group.links

    input_node = nodes.new(type="NodeGroupInput")
    input_node.location = (-1400.0, 0.0)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (-300.0, 0.0)
    links.new(input_node.outputs["t_colour"], bsdf.inputs["Base Color"])
    links.new(input_node.outputs["t_colour_alpha"], bsdf.inputs["Alpha"])

    sep_color_node = nodes.new("ShaderNodeSeparateColor")
    sep_color_node.location = (-1200.0, -200.0)
    one_minus_node = nodes.new("ShaderNodeMath")
    one_minus_node.operation = "SUBTRACT"
    one_minus_node.inputs[0].default_value = 1.0
    one_minus_node.location = (-1000.0, -200.0)
    links.new(input_node.outputs["t_spec"], sep_color_node.inputs["Color"])
    links.new(sep_color_node.outputs["Red"], one_minus_node.inputs[1])
    links.new(one_minus_node.outputs["Value"], bsdf.inputs["Roughness"])

    sep_color_node = nodes.new("ShaderNodeSeparateColor")
    sep_color_node.location = (-1200.0, -400.0)
    one_minus_node = nodes.new("ShaderNodeMath")
    one_minus_node.operation = "SUBTRACT"
    one_minus_node.inputs[0].default_value = 1.0
    one_minus_node.location = (-1000.0, -400.0)
    merge_color_node = nodes.new("ShaderNodeCombineColor")
    merge_color_node.location = (-800.0, -400.0)
    norm_map_node = nodes.new("ShaderNodeNormalMap")
    norm_map_node.location = (-600.0, -400.0)
    links.new(input_node.outputs["t_normal"], sep_color_node.inputs["Color"])
    links.new(sep_color_node.outputs["Green"], one_minus_node.inputs[1])
    links.new(sep_color_node.outputs["Red"], merge_color_node.inputs["Red"])
    links.new(one_minus_node.outputs["Value"], merge_color_node.inputs["Green"])
    links.new(sep_color_node.outputs["Blue"], merge_color_node.inputs["Blue"])
    links.new(merge_color_node.outputs["Color"], norm_map_node.inputs["Color"])
    links.new(norm_map_node.outputs["Normal"], bsdf.inputs["Normal"])

    output_node = nodes.new(type="NodeGroupOutput")
    output_node.location = (0.0, 0.0)
    links.new(bsdf.outputs["BSDF"], output_node.inputs["BSDF"])
    return group


def _create_gfx_layered_group() -> bpy.types.ShaderNodeTree:
    group = bpy.data.node_groups.new(name="gfx_layered", type="ShaderNodeTree")
    group.interface.new_socket(
        name="t_colour", in_out="INPUT", socket_type="NodeSocketColor"
    )
    socket = group.interface.new_socket(
        name="t_colour_alpha", in_out="INPUT", socket_type="NodeSocketFloat"
    )
    socket.default_value = 1.0
    socket.min_value = 0.0
    socket.max_value = 1.0
    group.interface.new_socket(
        name="t_normal", in_out="INPUT", socket_type="NodeSocketColor"
    )
    group.interface.new_socket(
        name="t_spec", in_out="INPUT", socket_type="NodeSocketColor"
    )
    group.interface.new_socket(
        name="t_colour2", in_out="INPUT", socket_type="NodeSocketColor"
    )
    socket = group.interface.new_socket(
        name="t_colour2_alpha", in_out="INPUT", socket_type="NodeSocketFloat"
    )
    socket.default_value = 1.0
    socket.min_value = 0.0
    socket.max_value = 1.0
    group.interface.new_socket(
        name="t_normal2", in_out="INPUT", socket_type="NodeSocketColor"
    )
    group.interface.new_socket(
        name="t_spec2", in_out="INPUT", socket_type="NodeSocketColor"
    )
    group.interface.new_socket(
        name="t_detail", in_out="INPUT", socket_type="NodeSocketColor"
    )
    group.interface.new_socket(
        name="t_mask", in_out="INPUT", socket_type="NodeSocketColor"
    )
    group.interface.new_socket(
        name="BSDF", in_out="OUTPUT", socket_type="NodeSocketShader"
    )

    nodes = group.nodes
    links = group.links

    input_node = nodes.new(type="NodeGroupInput")
    input_node.location = (-900.0, 0.0)

    group_tree = bpy.data.node_groups.get("gfx_world")
    if group_tree is None:
        group_tree = _create_gfx_world_group()

    group_node_0 = nodes.new(type="ShaderNodeGroup")
    group_node_0.node_tree = group_tree
    group_node_0.location = (-600.0, 0.0)
    links.new(input_node.outputs["t_colour"], group_node_0.inputs["t_colour"])
    links.new(
        input_node.outputs["t_colour_alpha"], group_node_0.inputs["t_colour_alpha"]
    )
    links.new(input_node.outputs["t_normal"], group_node_0.inputs["t_normal"])
    links.new(input_node.outputs["t_spec"], group_node_0.inputs["t_spec"])
    links.new(input_node.outputs["t_detail"], group_node_0.inputs["t_detail"])
    links.new(input_node.outputs["t_mask"], group_node_0.inputs["t_mask"])

    group_node_1 = nodes.new(type="ShaderNodeGroup")
    group_node_1.node_tree = group_tree
    group_node_1.location = (-600.0, -300.0)
    links.new(input_node.outputs["t_colour2"], group_node_1.inputs["t_colour"])
    links.new(
        input_node.outputs["t_colour2_alpha"], group_node_1.inputs["t_colour_alpha"]
    )
    links.new(input_node.outputs["t_normal2"], group_node_1.inputs["t_normal"])
    links.new(input_node.outputs["t_spec2"], group_node_1.inputs["t_spec"])
    links.new(input_node.outputs["t_detail"], group_node_1.inputs["t_detail"])
    links.new(input_node.outputs["t_mask"], group_node_1.inputs["t_mask"])

    # Mix layers using detail texture
    mix_shader_node = nodes.new("ShaderNodeMixShader")
    mix_shader_node.location = (-300.0, 0.0)
    output_node = nodes.new(type="NodeGroupOutput")
    output_node.location = (0.0, 0.0)
    links.new(input_node.outputs["t_detail"], mix_shader_node.inputs[0])
    links.new(group_node_0.outputs["BSDF"], mix_shader_node.inputs[1])
    links.new(group_node_1.outputs["BSDF"], mix_shader_node.inputs[2])
    links.new(mix_shader_node.outputs[0], output_node.inputs["BSDF"])
    return group


def _import_material(material_data: asset_reader.Material) -> bpy.types.Material:
    # Import images
    img_map: dict[str, bpy.types.Image] = {}
    for tex_type, tex_data in material_data.texture_map.items():
        img = import_tex(tex_data)
        prop_type, tex_type = tex_type.split(":")
        if prop_type == "sp":
            img_map[tex_type] = img

    # Create empty material
    material = bpy.data.materials.new(material_data.name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    nodes.clear()
    links.clear()

    # Create node group if necessary
    match material_data.shader_name:
        case "gfx_layered":
            group_tree = bpy.data.node_groups.get("gfx_layered")
            if group_tree is None:
                group_tree = _create_gfx_layered_group()
        case "gfx_world":
            group_tree = bpy.data.node_groups.get("gfx_world")
            if group_tree is None:
                group_tree = _create_gfx_world_group()
        case _:
            group_tree = bpy.data.node_groups.get(material_data.shader_name)
            if group_tree is None:
                group_tree = _create_gfx_world_group()
                group_tree.name = material_data.shader_name

    # Add group and output nodes
    group_node = nodes.new(type="ShaderNodeGroup")
    group_node.node_tree = group_tree
    group_node.location = (-300.0, 0.0)
    output_node = nodes.new("ShaderNodeOutputMaterial")
    links.new(group_node.outputs["BSDF"], output_node.inputs["Surface"])

    x_off = -900.0
    y_off = 0.0
    for img_type, img in img_map.items():
        img_node = nodes.new("ShaderNodeTexImage")
        img_node.image = img
        img_node.location = (x_off, y_off)

        match img_type:
            case "t_colour":
                img.colorspace_settings.name = "sRGB"
            case "t_normal":
                img.colorspace_settings.name = "Non-Color"
            case "t_spec":
                img.colorspace_settings.name = "Non-Color"
            case "t_colour2":
                img.colorspace_settings.name = "sRGB"
            case "t_normal2":
                img.colorspace_settings.name = "Non-Color"
            case "t_spec2":
                img.colorspace_settings.name = "Non-Color"
            case "t_detail":
                img.colorspace_settings.name = "Non-Color"
            case "t_mask":
                img.colorspace_settings.name = "Non-Color"
                uv_node = nodes.new("ShaderNodeUVMap")
                uv_node.uv_map = "UVMap1"
                uv_node.location = (x_off - 300.0, y_off)
                links.new(uv_node.outputs["UV"], img_node.inputs["Vector"])
            case _:
                img.colorspace_settings.name = "Non-Color"

        color_input = group_node.inputs.get(img_type)
        if color_input is not None:
            links.new(img_node.outputs["Color"], color_input)
        alpha_input = group_node.inputs.get(f"{img_type}_alpha")
        if alpha_input is not None:
            links.new(img_node.outputs["Alpha"], alpha_input)
        y_off -= 300.0
    return material


def _decode_normals(hi: npt.NDArray, lo: npt.NDArray) -> npt.NDArray:
    hi = hi.astype(np.float32) - 128.0
    lo = lo.astype(np.float32)
    uv = (np.stack([np.abs(hi), lo], axis=1) - 64.0) / 63.0
    mag = np.abs(uv)
    v = np.column_stack([mag, 1.0 - mag.sum(axis=1)])
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    return v * np.column_stack([np.sign(uv), np.sign(hi)])


def import_skl(
    context: bpy.types.Context, skeleton: asset_reader.Skeleton
) -> bpy.types.Object:
    armature = bpy.data.armatures.new(str(skeleton.bone_group_id))
    armature_obj = bpy.data.objects.new(skeleton.name, armature)
    context.collection.objects.link(armature_obj)
    context.view_layer.objects.active = armature_obj

    # Create bones
    bpy.ops.object.mode_set(mode="EDIT")
    new_bones: list[bpy.types.EditBone] = []
    for bone_data in skeleton.bones:
        bone = armature.edit_bones.new(bone_data.name)
        bone.matrix = _convert_matrix(bone_data.transform)
        bone.length = 0.15
        new_bones.append(bone)

    # Reparent bones
    for bone, bone_data in zip(new_bones, skeleton.bones):
        if bone_data.parent_index > -1:
            bone.parent = new_bones[bone_data.parent_index]
    bpy.ops.object.mode_set(mode="OBJECT")
    return armature_obj


def _remap_bone_indices(shape: asset_reader.Shape) -> npt.NDArray:
    local_indices = shape.vertices["indices"]
    bone_indices = local_indices.copy()

    # Reversed so that when a vertex is shared between batches, the earliest batch wins
    for batch in reversed(shape.batches):
        palette_start = batch.bone_pal_start_idx
        palette = shape.bone_palette[palette_start : palette_start + batch.bone_pal_len]

        face_start = batch.face_start_index
        batch_vertices = shape.face_indices[
            face_start : face_start + batch.face_index_count
        ]

        bone_indices[batch_vertices] = palette[local_indices[batch_vertices]]
    return bone_indices


def _import_shape(
    context: bpy.types.Context,
    shape: asset_reader.Shape,
    armature_obj: bpy.types.Object | None,
    bone_names: list[str] | None,
) -> bpy.types.Object | None:
    if len(shape.vertices) == 0 or shape.vertices.dtype.names is None:
        return None

    mesh = bpy.data.meshes.get(shape.file_name)
    if mesh is None:
        mesh = bpy.data.meshes.new(shape.file_name)

        # Import positions
        mesh.vertices.add(len(shape.vertices))
        mesh.vertices.foreach_set("co", shape.vertices["position"].ravel())

        # Import triangles
        face_indices = shape.face_indices.astype(np.int32)
        tri_count = len(face_indices) // 3
        mesh.loops.add(len(face_indices))
        mesh.loops.foreach_set("vertex_index", face_indices)
        mesh.polygons.add(tri_count)
        mesh.polygons.foreach_set(
            "loop_start", np.arange(tri_count, dtype=np.int32) * 3
        )
        mesh.update(calc_edges=True)

        # Import UVs
        for i in range(3):
            attr_name = f"uv_{i}"
            if attr_name not in shape.vertices.dtype.names:
                continue
            uvs = shape.vertices[attr_name][:, :2].astype(np.float32)
            uvs[:, 1] = 1.0 - uvs[:, 1]
            uvs = uvs[shape.face_indices]
            uv_layer = mesh.uv_layers.new(name=f"UVMap{i}")
            uv_layer.data.foreach_set("uv", uvs.ravel())

        # Import normals
        if "normal" in shape.vertices.dtype.names:
            raw_normals = shape.vertices["normal"]
            if raw_normals.dtype == np.uint8:
                normals = _decode_normals(raw_normals[:, 2], raw_normals[:, 3])
            else:
                normals = raw_normals
            mesh.normals_split_custom_set_from_vertices(normals)

        # Import vertex colors
        if "color" in shape.vertices.dtype.names:
            vertex_color_attr = mesh.color_attributes.new(
                "Color", "BYTE_COLOR", "POINT"
            )
            colors = shape.vertices["color"].astype(np.float32) / 255.0
            vertex_color_attr.data.foreach_set("color", colors.ravel())

        # Import materials
        for mat_data in shape.materials:
            if mat_data.name in bpy.data.materials:
                mesh.materials.append(bpy.data.materials.get(mat_data.name))
            else:
                mesh.materials.append(_import_material(mat_data))

        # Assign materials
        poly_materials = np.zeros(tri_count, dtype=np.int32)
        for batch in shape.batches:
            start = batch.face_start_index // 3
            end = start + batch.face_index_count // 3
            poly_materials[start:end] = batch.material_index
        mesh.polygons.foreach_set("material_index", poly_materials)

    # Attempt to get name from delimited name
    mesh_name = "Mesh"
    for name in shape.internal_name.split("|")[2:]:
        if name == "EXPORT":
            break
        mesh_name = name

    # Create mesh object
    mesh_obj = bpy.data.objects.new(mesh_name, mesh)
    mesh_obj.matrix_basis = _convert_matrix(shape.transform)
    context.collection.objects.link(mesh_obj)

    # Attach mesh to armature
    if armature_obj is None:
        return mesh_obj
    mesh_obj.parent = armature_obj
    modifier = mesh_obj.modifiers.new("Armature", "ARMATURE")
    modifier.object = armature_obj

    # Create vertex groups
    if bone_names is None:
        return mesh_obj
    vertex_groups = [mesh_obj.vertex_groups.new(name=name) for name in bone_names]

    # Import bone indices and weights
    if (
        "indices" not in shape.vertices.dtype.names
        or "weights" not in shape.vertices.dtype.names
    ):
        return mesh_obj
    if len(shape.bone_palette) > 0:
        bone_indices = _remap_bone_indices(shape)
    else:
        bone_indices = shape.vertices["indices"]
    weights = shape.vertices["weights"]

    for slot in range(weights.shape[1]):
        used = np.flatnonzero(weights[:, slot] > 0)
        slot_bones = bone_indices[used, slot]
        slot_weights = weights[used, slot]
        for bone_index in np.unique(slot_bones):
            in_bone = slot_bones == bone_index
            for weight in np.unique(slot_weights[in_bone]):
                vertex_groups[bone_index].add(
                    used[in_bone & (slot_weights == weight)].tolist(),
                    weight / 255.0,
                    "ADD",
                )
    return mesh_obj


def import_model(
    context: bpy.types.Context,
    model: asset_reader.Model,
    armature_obj: bpy.types.Object | None,
    bone_names: list[str] | None,
    use_global_matrices: bool,
) -> bpy.types.Object:
    if armature_obj is not None:
        root_obj = armature_obj
    else:
        root_obj = bpy.data.objects.new(model.name, None)
        context.collection.objects.link(root_obj)

    model_objects = [root_obj]
    for node in model.nodes:
        if node.model is model:
            # Import root model shapes
            for shape in node.model.shapes:
                shape_obj = _import_shape(context, shape, armature_obj, bone_names)
                if shape_obj is not None:
                    shape_obj.parent = root_obj
        else:
            # Import child model
            model_objects.append(
                import_model(
                    context, node.model, armature_obj, bone_names, use_global_matrices
                )
            )

    # Import node hierarchy and transforms
    for node, model_obj in zip(model.nodes, model_objects):
        if model_obj is not root_obj:
            if node.parent_id == -1:
                model_obj.parent = root_obj
            else:
                model_obj.parent = model_objects[node.parent_id]

        if use_global_matrices:
            model_obj.matrix_world = _convert_matrix(node.transform)
        else:
            model_obj.matrix_local = _convert_matrix(node.transform)
    return root_obj
