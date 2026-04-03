import uuid
from typing import Literal
from pydantic import BaseModel, Field


class SignInDto(BaseModel):
    number: str = Field(
        pattern=r"^\+7\d{10}$",
        examples=["+77474156800"],
        description="Номер организации (логин)"
    )
    password: str = Field(
        min_length=8,
        examples=["admin123"],
        description="Пароль организации"
    )
    device_id: str = Field(
        min_length=4,
        examples=["a1b2c3d4e5f6", "F6A1-22C9-9BFF"],
        description="Уникальный идентификатор устройства (Android: ANDROID_ID, iOS: IDFV)"
    )
    device_os: Literal["Android", "iOS"] = Field(
        examples=["Android"],
        description="ОС устройства"
    )


class SignUpDto(BaseModel):
    name: str = Field(
        min_length=2,
        examples=["Hello"]
    )
    fullname: str = Field(
        min_length=2,
        examples=["Chingizkhan Json"]
    )
    password: str = Field(
        min_length=8,
        examples=["admin123"]
    )
    number: str = Field(
        pattern=r"^\+7\d{10}$",
        examples=["+77474156800"]
    )
    captcha_id: uuid.UUID = Field()
    captcha_text: str = Field()
