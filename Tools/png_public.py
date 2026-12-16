"""Strip Blender source-path metadata when distributing PNGs. Preserve image chunks verbatim."""
def portable_png(data):
    if not data.startswith(b'\x89PNG\r\n\x1a\n'):raise ValueError('PNG required')
    i=8
    result=[data[:8]]
    while i<len(data):
        end=i+12+int.from_bytes(data[i:i+4],'big')
        if end>len(data):raise ValueError('Truncated PNG')
        kind=data[i+4:i+8]
        if kind not in (b'eXIf',b'tEXt',b'iTXt',b'zTXt'):
            result.append(data[i:end])
        i=end
    return b''.join(result)
