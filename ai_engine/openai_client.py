"""OpenAI Integration Client"""
from openai import OpenAI
from config import Config


class OpenAIClient:
    """OpenAI API client for processing conversations"""

    def __init__(self):
        if not Config.OPENAI_API_KEY:
            raise RuntimeError('OPENAI_API_KEY is not configured')
        self.client = OpenAI(api_key=Config.OPENAI_API_KEY)
        self.model = Config.OPENAI_MODEL
        self.conversation_history = []

    def get_response(self, user_input):
        """Get a response from OpenAI and retain the conversation."""
        messages = self.conversation_history + [{
            "role": "user",
            "content": user_input
        }]
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=150,
            temperature=0.7
        )

        bot_message = response.choices[0].message.content
        if not bot_message:
            raise RuntimeError('OpenAI returned an empty response')

        self.conversation_history = messages + [{
            "role": "assistant",
            "content": bot_message
        }]
        return bot_message

    def reset_conversation(self):
        """Reset conversation history."""
        self.conversation_history = []

    def set_system_prompt(self, prompt):
        """Set system prompt for conversation."""
        self.conversation_history = [{
            "role": "system",
            "content": prompt
        }]
