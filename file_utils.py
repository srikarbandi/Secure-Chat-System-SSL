import os
import base64

def encode_file_to_base64(filepath):
    if not os.path.exists(filepath):
        return None, None

    with open(filepath, "rb") as f:
        data = f.read()

    encoded = base64.b64encode(data).decode()
    return os.path.basename(filepath), encoded

def save_base64_file(filename, data, folder):
    if not os.path.exists(folder):
        os.makedirs(folder)

    path = os.path.join(folder, filename)

    with open(path, "wb") as f:
        f.write(base64.b64decode(data))

    return path