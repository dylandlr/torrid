"""Extract the original glTF textures and record their semantics for Unreal."""
from pathlib import Path
import argparse
import io
import json
import struct
import hashlib
from PIL import Image, ImageOps


def extract(path, folder):
    data = path.read_bytes()
    magic, version, total = struct.unpack_from('<4sII', data)
    assert (magic, version, total) == (b'glTF', 2, len(data))
    size, kind = struct.unpack_from('<I4s', data, 12)
    assert kind == b'JSON'
    gltf = json.loads(data[20:20 + size])
    binary = memoryview(data)[28 + size:]
    folder.mkdir(parents=True, exist_ok=True)
    materials = []
    for index, material in enumerate(gltf.get('materials', [])):
        pbr = material.get('pbrMetallicRoughness', {})
        record = {'name': material.get('name', f'Material_{index}'),
                  'double_sided': material.get('doubleSided',False),
                  'base_factor': pbr.get('baseColorFactor', [1, 1, 1, 1]),
                  'metallic_factor': pbr.get('metallicFactor', 1),
                  'roughness_factor': pbr.get('roughnessFactor', 1), 'maps': {}}
        for key, binding in [('Color', pbr.get('baseColorTexture')),
                             ('MR', pbr.get('metallicRoughnessTexture')),
                             ('AO', material.get('occlusionTexture')),
                             ('Normal', material.get('normalTexture'))]:
            if not binding:
                continue
            texture = gltf['textures'][binding['index']]
            source = texture.get('source')
            if source is None:
                source = texture['extensions']['EXT_texture_webp']['source']
            image = gltf['images'][source]
            view = gltf['bufferViews'][image['bufferView']]
            offset = view.get('byteOffset', 0)
            im = Image.open(io.BytesIO(binary[offset:offset + view['byteLength']])).convert('RGB')
            if key == 'Normal':
                red, green, blue = im.split()
                im = Image.merge('RGB', (red, ImageOps.invert(green), blue))
            target = folder / f'T_{path.stem}_{index}_{key}.png'
            im.save(target, compress_level=3)
            record['maps'][key] = {'file': target.name, 'size': list(im.size),
                                   'uv': binding.get('texCoord', 0)}
        materials.append(record)
    report = {'asset': path.stem, 'sha256': hashlib.sha256(data).hexdigest(),
              'materials': materials, 'mesh_count': len(gltf['meshes']),
              'skins': len(gltf.get('skins', [])),
              'vertex_color': any('COLOR_0' in p['attributes'] for m in gltf['meshes'] for p in m['primitives'])}
    (folder / 'material.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    extract(args.source, args.destination)
