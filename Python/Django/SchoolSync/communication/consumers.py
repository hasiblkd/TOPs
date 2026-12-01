import json
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from .models import ChatConversation, ChatMessage, ChatParticipant


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.conversation_id = self.scope["url_route"]["kwargs"]["conversation_id"]
        self.room_group_name = f"chat_{self.conversation_id}"
        user = self.scope.get("user")
        if not user or not user.is_authenticated:
            await self.close()
            return
        is_member = await self._is_participant(user.id, self.conversation_id)
        if not is_member:
            await self.close()
            return
        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, "room_group_name"):
            await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data):
        data = json.loads(text_data)
        user = self.scope["user"]
        event_type = data.get("type", "message")
        if event_type == "typing":
            await self.channel_layer.group_send(
                self.room_group_name,
                {"type": "chat_typing", "sender": user.get_full_name() or user.email},
            )
            return
        content = (data.get("message") or "").strip()
        if not content:
            return
        msg = await self._save_message(user.id, self.conversation_id, content)
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat_message",
                "id": msg.id,
                "sender": user.get_full_name() or user.email,
                "sender_id": user.id,
                "message": msg.content,
                "timestamp": msg.created_at.strftime("%H:%M"),
            },
        )

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({"event": "message", **event}))

    async def chat_typing(self, event):
        await self.send(text_data=json.dumps({"event": "typing", **event}))

    @database_sync_to_async
    def _is_participant(self, user_id, conversation_id):
        return ChatParticipant.objects.filter(conversation_id=conversation_id, user_id=user_id).exists()

    @database_sync_to_async
    def _save_message(self, user_id, conversation_id, content):
        conv = ChatConversation.objects.get(pk=conversation_id)
        return ChatMessage.objects.create(conversation=conv, sender_id=user_id, content=content)
