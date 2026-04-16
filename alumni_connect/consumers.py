from django.db.models import Q
from asgiref.sync import sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from .models import ChatConversation, ChatMessage


class ChatConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.conversation_id = self.scope["url_route"]["kwargs"]["conversation_id"]
        self.room_group_name = f"chat_{self.conversation_id}"
        user = self.scope.get("user")

        if not user or user.is_anonymous or not await self._is_member(user.id, self.conversation_id):
            await self.close(code=4003)
            return

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive_json(self, content, **kwargs):
        message_text = (content.get("message") or "").strip()
        user = self.scope.get("user")
        if not message_text or not user or user.is_anonymous:
            return

        message = await self._create_message(self.conversation_id, user.id, message_text)
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat.message",
                "payload": message,
            },
        )

    async def chat_message(self, event):
        await self.send_json(event["payload"])

    @sync_to_async
    def _is_member(self, user_id, conversation_id):
        return ChatConversation.objects.filter(id=conversation_id).filter(Q(student_id=user_id) | Q(alumni_id=user_id)).exists()

    @sync_to_async
    def _create_message(self, conversation_id, sender_id, message_text):
        conversation = ChatConversation.objects.get(id=conversation_id)
        message = ChatMessage.objects.create(conversation=conversation, sender_id=sender_id, message=message_text)
        conversation.last_message_at = message.created_at
        conversation.save(update_fields=["last_message_at"])
        return {
            "id": message.id,
            "conversation_id": conversation.id,
            "sender_id": sender_id,
            "message": message.message,
            "created_at": message.created_at.isoformat(),
        }
