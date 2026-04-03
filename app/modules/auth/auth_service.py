from datetime import timedelta
from fastapi import HTTPException
from fastapi.responses import JSONResponse
from app.core.logger import logger
from app.modules.auth.auth_dto import SignInDto, SignUpDto
from app.core.security import (
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.modules.organization.organization_service import OrganizationService
from app.modules.device.device_service import DeviceService, MAX_DEVICES_PER_ORG
from captcha.image import ImageCaptcha
import base64
from io import BytesIO
import random
import string
import uuid
from app.core.redis import r


class AuthService():
  def __init__(self):
    self.service = OrganizationService()
    self.device_service = DeviceService()

  def sign_in(self, data: SignInDto):
    """
    Sign-in с проверкой зарегистрированного устройства.
    Ожидает в SignInDto:
      number: str (+7XXXXXXXXXX)
      password: str
      device_id: str
      device_os: Literal["Android","iOS"]
    """
    try:
      # 0) Организация + пароль
      org = self.service.findOne(number=data.number)
      if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

      if not verify_password(data.password, org.password):
        raise HTTPException(status_code=401, detail="INVALID_CREDENTIALS")

      org_id = str(org.id)

      # 1) Нормализуем device_id (убираем случайные пробелы)
      did = data.device_id.strip()

      # 2) Ищем устройство по device_id в рамках организации
      device = self.device_service.findByDeviceId(did, org_id)

      if device:
        # (опционально) Жёстко проверяем совпадение ОС
        if device.device_os != data.device_os:
          logger.info(
            "OS mismatch for device %s: stored=%s, got=%s",
            did, device.device_os, data.device_os
          )
          return JSONResponse(
            status_code=409,
            content={"status": "DEVICE_OS_MISMATCH", "expected_os": device.device_os}
          )

        # ✅ Устройство найдено — входим без проверки лимита
        logger.info("FOUND device %s for org %s -> login OK", did, org_id)
        payload = {"id": org_id, "name": org.name, "number": org.number}
        token = create_access_token(payload, expires_delta=timedelta(days=7))
        refresh_token = create_refresh_token(payload, expires_delta=timedelta(days=14))
        return {
          "status": "OK",
          "organization_id": org_id,
          "organization_name": org.name,
          "access_token": token,
          "refresh_token": refresh_token
        }

      # 3) Устройство не найдено — проверяем лимит (только для новых устройств)
      cnt = self.device_service.countByOrg(org_id)
      if cnt >= MAX_DEVICES_PER_ORG:
        logger.info(
          "LOGIN with new device blocked: limit reached (%s/%s) for org %s",
          cnt, MAX_DEVICES_PER_ORG, org_id
        )
        return JSONResponse(
          status_code=403,
          content={"status": "DEVICE_LIMIT_REACHED", "max": MAX_DEVICES_PER_ORG}
        )

      # 4) Устройство не зарегистрировано, но лимит не превышен — фронт открывает Add-device
      logger.info(
        "LOGIN with new device allowed to register (org=%s, have=%s, os=%s)",
        org_id, cnt, data.device_os
      )
      return JSONResponse(
        status_code=409,
        content={"status": "DEVICE_NOT_REGISTERED", "org_id": org_id, "expected_os": data.device_os}
      )

    except HTTPException as e:
      raise e
    except Exception as e:
      logger.error("error %s", e)
      raise HTTPException(status_code=500, detail="Server error")

  def sign_up(self, data: SignUpDto):
    try:
      is_verified = self.verify_captcha(data.captcha_id, data.captcha_text)
      if not is_verified:
        raise HTTPException(status_code=422, detail="Invalid captcha text")

      org = self.service.create(data)
      payload = {"id": str(org.id), "name": org.name, "number": org.number}
      token = create_access_token(payload, expires_delta=timedelta(days=7))
      refresh_token = create_refresh_token(payload, expires_delta=timedelta(days=14))
      return {
        "organization_id": str(org.id),
        "organization_name": org.name,
        "access_token": token,
        "refresh_token": refresh_token
      }
    except HTTPException as e:
      raise e
    except Exception as e:
      logger.error("error %s", e)
      raise HTTPException(status_code=500)

  def get_captcha(self):
    image = ImageCaptcha(width=240, height=100)
    text = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    data = image.generate(text)
    image_bytes = BytesIO(data.read())

    unique_catpcha_id = uuid.uuid4()
    b64_str = base64.b64encode(image_bytes.getvalue()).decode("utf-8")
    captcha_id = f"captcha-{unique_catpcha_id}"

    r.set(captcha_id, text, ex=300)
    return JSONResponse(content={
        "id": str(unique_catpcha_id),
        "image": f"data:image/png;base64,{b64_str}"
    })

  def verify_captcha(self, id: str, text: str) -> bool:
    captcha_id = f"captcha-{id}"
    captcha_text = r.get(captcha_id)
    if captcha_text is None:
        return False
    captcha_text = captcha_text.decode("utf-8")
    return captcha_text == text.upper()

  def refresh_token(self, refresh_token: str):
    try:
      payload = decode_token(refresh_token)
      if not payload:
          raise HTTPException(status_code=401, detail="Invalid refresh token")

      org = self.service.findOne(id=payload.get("id"))
      if not org:
          raise HTTPException(status_code=404, detail="Organization not found")

      new_access = create_access_token(payload, expires_delta=timedelta(days=7))
      new_refresh = create_refresh_token(payload, expires_delta=timedelta(days=14))

      return JSONResponse(content={
          "access_token": new_access,
          "refresh_token": new_refresh
      })
    except HTTPException as e:
      raise e
    except Exception as e:
      logger.error("refresh error %s", e)
      raise HTTPException(status_code=500, detail="Server error")
