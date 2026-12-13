"""Enforce a streaming request ceiling before parsers spool unbounded bodies."""
from fastapi import HTTPException

class BodyLimit:
    def __init__(self,app,limit=11*1024*1024):self.app=app;self.limit=limit
    async def __call__(self,scope,receive,send):
        if scope['type']!='http':return await self.app(scope,receive,send)
        count=0
        async def bounded_receive():
            nonlocal count
            message=await receive()
            if message['type']=='http.request':
                count+=len(message.get('body',b''))
                if count>self.limit:raise HTTPException(413,'Request exceeds streaming11 MiB limit')
            return message
        return await self.app(scope,bounded_receive,send)
