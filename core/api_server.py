# core/api_server.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional

from core.character import CharacterManager
from core.chat_engine import ChatEngine

app = FastAPI(title="Character Chat API", version="0.1.0")

character_manager = CharacterManager()
chat_engine = ChatEngine()  # API key 会从环境变量读取


class CharacterIn(BaseModel):
    name: str
    personality: Optional[str] = ""
    background: Optional[str] = ""
    style: Optional[str] = ""


class MessageIn(BaseModel):
    character: str
    message: str


#获取角色名列表
@app.get("/characters", response_model=List[str])
def list_characters():
    return character_manager.get_all_characters()


#创建新角色
@app.post("/characters")
def create_character(char: CharacterIn):
    data = character_manager.create_character(char.dict())
    return {"ok": True, "character": data}


#更新角色
@app.put("/characters/{name}")
def update_character(name: str, char: CharacterIn):
    if name != char.name:
        raise HTTPException(status_code=400, detail="路径和主体中的名称不一致")
    data = character_manager.update_character(char.dict())
    return {"ok": True, "character": data}


#获取角色
@app.get("/characters/{name}")
def get_character(name: str):
    try:
        data = character_manager.load_character(name)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="角色不存在")
    return data


#删除角色
@app.delete("/characters/{name}")
def delete_character(name: str):
    character_manager.delete_character(name)
    return {"ok": True}


#给定character与message，返回reply
@app.post("/chat")
def chat(in_msg: MessageIn):
    try:
        character = character_manager.load_character(in_msg.character)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="角色不存在")

    chat_engine.set_character(character)
    reply = chat_engine.send_message(in_msg.message)
    return {"reply": reply}


# 运行： uvicorn core.api_server:app --reload --port 8000
