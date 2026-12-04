import json
import sys

from contextlib import AsyncExitStack

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.config import BASE_DIR


class SentinelMCPClient:

    def __init__(self):
        self.stack = AsyncExitStack()
        self.session = None

    async def __aenter__(self):

        parameters = StdioServerParameters(
            command=sys.executable,
            args=["-m", "app.mcp_server"],
            cwd=str(BASE_DIR),
        )

        try:
            read, write = (
                await self.stack.enter_async_context(
                    stdio_client(parameters)
                )
            )

            self.session = (
                await self.stack.enter_async_context(
                    ClientSession(read, write)
                )
            )

            await self.session.initialize()

            return self

        except BaseException:
            await self.stack.aclose()
            raise

    async def __aexit__(
        self,
        exc_type,
        exc_value,
        traceback,
    ):
        await self.stack.aclose()

    async def list_tools(self) -> list[dict]:

        response = await self.session.list_tools()

        return [
            {
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.inputSchema,
            }
            for tool in response.tools
        ]

    async def call_tool(
        self,
        name: str,
        arguments: dict,
    ) -> dict:

        response = await self.session.call_tool(
            name,
            arguments=arguments,
        )

        if response.isError:

            messages = [
                item.text
                for item in response.content
                if item.type == "text"
            ]

            raise RuntimeError(
                " ".join(messages)
            )

        structured = getattr(
            response,
            "structuredContent",
            None,
        )

        if isinstance(structured, dict):
            return structured

        for item in response.content:

            if item.type == "text":

                try:
                    data = json.loads(item.text)

                    if isinstance(data, dict):
                        return data

                    return {"result": data}

                except json.JSONDecodeError:
                    return {"result": item.text}

        raise RuntimeError(
            "MCP tool returned no usable content"
        )