import json

def make_message(msg_type, data):
    return json.dumps({"type": msg_type, "data": data}).encode()

def parse_message(raw_data):
    try:
        return json.loads(raw_data.decode())
    except:
        return None