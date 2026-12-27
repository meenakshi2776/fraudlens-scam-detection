"""Request bodies for the JSON API."""

from typing import Literal

from pydantic import BaseModel, Field

Category = Literal["Low Risk", "Medium Risk", "High Risk", "Critical Risk"]
Kind = Literal["message", "url"]


class MessageRequest(BaseModel):
    # Generous outer bound; the analyser applies the real limit with a clearer error.
    text: str = Field(max_length=100_000)
    save_excerpt: bool = False


class URLRequest(BaseModel):
    url: str = Field(max_length=20_000)
    save_excerpt: bool = False
