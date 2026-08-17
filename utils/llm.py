import os
import json
import logging
from dotenv import load_dotenv

# Setup logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("LLMClient")

# Lazy imports to support environment flexibility
openai_client = None
gemini_client_configured = False

class LLMClient:
    def __init__(self):
        load_dotenv()
        self.provider = os.getenv("LLM_PROVIDER", "fallback").lower()
        self.api_key = os.getenv("LLM_API_KEY", "")
        self.base_url = os.getenv("LLM_BASE_URL", "")
        self.model_name = os.getenv("LLM_MODEL", "gemini-2.5-flash")
        
        # Configure Gemini if specified
        if self.provider == "gemini" and self.api_key:
            try:
                import google.generativeai as genai
                genai.configure(api_key=self.api_key)
                global gemini_client_configured
                gemini_client_configured = True
                logger.info(f"Gemini provider configured with model {self.model_name}")
            except Exception as e:
                logger.error(f"Failed to configure Gemini: {e}")
                self.provider = "fallback"
                
        # Configure OpenAI if specified
        elif self.provider in ["openai", "openai_compatible"] and self.api_key:
            try:
                from openai import OpenAI
                global openai_client
                if self.base_url:
                    openai_client = OpenAI(api_key=self.api_key, base_url=self.base_url)
                else:
                    openai_client = OpenAI(api_key=self.api_key)
                logger.info(f"OpenAI provider configured with model {self.model_name}")
            except Exception as e:
                logger.error(f"Failed to configure OpenAI: {e}")
                self.provider = "fallback"
                
        elif self.provider == "ollama":
            logger.info("Ollama provider configured. Target URL: http://localhost:11434")

    def call(self, prompt: str, system_prompt: str = "") -> str:
        """Call the configured LLM provider and return the raw text response."""
        if self.provider == "fallback":
            # Deterministic fallback handles queries locally, return empty to let caller check fallback data.
            return ""
            
        if self.provider == "gemini" and gemini_client_configured:
            try:
                import google.generativeai as genai
                # Pass system instruction if supported, otherwise concatenate
                model = genai.GenerativeModel(
                    model_name=self.model_name,
                    system_instruction=system_prompt if system_prompt else None
                )
                response = model.generate_content(prompt)
                return response.text.strip()
            except Exception as e:
                logger.error(f"Gemini API call failed: {e}. Falling back to deterministic mode.")
                return ""
                
        if self.provider in ["openai", "openai_compatible"] and openai_client:
            try:
                messages = []
                if system_prompt:
                    messages.append({"role": "system", "content": system_prompt})
                messages.append({"role": "user", "content": prompt})
                
                response = openai_client.chat.completions.create(
                    model=self.model_name,
                    messages=messages,
                    temperature=0.0
                )
                return response.choices[0].message.content.strip()
            except Exception as e:
                logger.error(f"OpenAI API call failed: {e}. Falling back to deterministic mode.")
                return ""
                
        if self.provider == "ollama":
            try:
                import requests
                url = self.base_url or "http://localhost:11434/api/chat"
                payload = {
                    "model": self.model_name,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    "stream": False,
                    "options": {"temperature": 0.0}
                }
                res = requests.post(url, json=payload, timeout=30)
                if res.status_code == 200:
                    return res.json()["message"]["content"].strip()
            except Exception as e:
                logger.error(f"Ollama call failed: {e}. Falling back to deterministic mode.")
                return ""
                
        return ""
