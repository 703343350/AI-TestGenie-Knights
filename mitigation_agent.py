import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv
from openai import AzureOpenAI


@dataclass
class AgentConfig:
    api_key: str
    endpoint: str
    api_version: str
    model: str


class MitigationAgent:
    def __init__(self, config: AgentConfig, system_prompt: str):
        self.config = config
        self.system_prompt = system_prompt

        if not self.config.api_key:
            raise ValueError("AZURE_OPENAI_API_KEY is missing from .env file")

        if not self.config.endpoint:
            raise ValueError("AZURE_OPENAI_ENDPOINT is missing from .env file")

        if not self.config.api_version:
            raise ValueError("AZURE_OPENAI_API_VERSION is missing from .env file")

        if not self.config.model:
            raise ValueError("AZURE_OPENAI_MODEL is missing from .env file")

        self.client = AzureOpenAI(
            api_key=self.config.api_key,
            azure_endpoint=self.config.endpoint,
            api_version=self.config.api_version,
        )

    def generate(self, input_text: str) -> str:
        response = self.client.responses.create(
            model=self.config.model,
            instructions=self.system_prompt,
            input=input_text,
        )

        return response.output_text


def load_agent_from_env(system_prompt: str) -> MitigationAgent:
    base_dir = Path(__file__).resolve().parent
    env_path = base_dir / ".env"

    load_dotenv(dotenv_path=env_path, override=True)

    config = AgentConfig(
        api_key=os.getenv("AZURE_OPENAI_API_KEY", ""),
        endpoint=os.getenv("AZURE_OPENAI_ENDPOINT", ""),
        api_version=os.getenv("AZURE_OPENAI_API_VERSION", ""),
        model=os.getenv("AZURE_OPENAI_MODEL", ""),
    )

    return MitigationAgent(config=config, system_prompt=system_prompt)