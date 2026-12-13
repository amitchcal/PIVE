import hashlib,hmac,secrets,time,re

def signed_headers(raw: bytes,secret: str,key_id='local-v1',domain='callback',timestamp=None,nonce=None):
    stamp=str(int(time.time()) if timestamp is None else timestamp);nonce=nonce or secrets.token_hex(16)
    prefix=f'{domain}.{stamp}.{nonce}.'.encode()
    signature=hmac.new(secret.encode(),prefix+raw,hashlib.sha256).hexdigest()
    return {'X-PIVE-Key-Id':key_id,'X-PIVE-Timestamp':stamp,'X-PIVE-Nonce':nonce,'X-PIVE-Signature':signature}

def verify_headers(raw,headers,settings,domain='callback'):
    key_id=headers.get('x-pive-key-id','');nonce=headers.get('x-pive-nonce','');stamp=headers.get('x-pive-timestamp','');sig=headers.get('x-pive-signature','')
    keys={settings.callback_key_id:settings.callback_secret,settings.previous_callback_key_id:settings.previous_callback_secret}
    key=keys.get(key_id,'')
    if len(key)<32 or not 16<=len(nonce)<=128 or len(stamp)>16 or not re.fullmatch(r'[0-9a-f]{64}',sig):return False
    try:
        if abs(time.time()-int(stamp))>300:return False
    except ValueError:return False
    expected=signed_headers(raw,key,key_id,domain,stamp,nonce)['X-PIVE-Signature']
    return hmac.compare_digest(expected,sig)
