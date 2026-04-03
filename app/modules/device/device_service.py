from fastapi import HTTPException
from app.core.logger import logger
from app.schemas import CreateDevice, UpdateDevice, DevicePublic
from app.modules.device.device_repository import DeviceRepository

MAX_DEVICES_PER_ORG = 3  # <— лимит по ТЗ

ALLOWED_OS = {"Android", "iOS"}

class DeviceService():
    def __init__(self):
        self.repo = DeviceRepository()

    # === guards ===
    def ensureLimit(self, org_id: str):
        if self.repo.countByOrg(org_id) >= MAX_DEVICES_PER_ORG:
            raise HTTPException(status_code=403, detail="DEVICE_LIMIT_REACHED")

    # === public ===
    def create(self, data: CreateDevice, org_id: str) -> DevicePublic:
        try:
            # OS тексеріс
            if data.device_os not in ALLOWED_OS:
                raise HTTPException(status_code=422, detail="device_os must be 'Android' or 'iOS'")

            self.ensureLimit(org_id)
            return self.repo.create(data, org_id)
        except HTTPException:
            raise
        except Exception as e:
            logger.error("error %s", e)
            raise HTTPException(status_code=409, detail="DEVICE_ID_ALREADY_USED")


    def findById(self, id: str, org_id: str) -> DevicePublic | None:
        try:
            device = self.repo.findById(id, org_id)
            if not device:
                raise HTTPException(status_code=404, detail="Device not found")
            return device
        except HTTPException as e:
            raise e
        except Exception as e:
            logger.error("error %s", e)
            raise HTTPException(status_code=500, detail="Failed to get device")

    def findAll(self, org_id: str, skip: int | None = None, limit: int | None = None) -> list[DevicePublic]:
        try:
            return self.repo.findAll(org_id, skip, limit)
        except Exception as e:
            logger.error("error %s", e)
            raise HTTPException(status_code=500, detail="Failed to get devices")

    def updateById(self, id: str, data: UpdateDevice, org_id: str) -> DevicePublic:
        try:
            device = self.findById(id, org_id)
            if not device:
                raise HTTPException(status_code=404, detail="Device not found")
            return self.repo.updateById(id, data, org_id)
        except HTTPException as e:
            raise e
        except Exception as e:
            logger.error("%s", e)
            raise HTTPException(status_code=500, detail="Failed to update device")

    def deleteById(self, id: str, org_id: str) -> DevicePublic | None:
        try:
            device = self.findById(id, org_id)
            if not device:
                raise HTTPException(status_code=404, detail="Device not found")
            return self.repo.deleteById(id, org_id)
        except HTTPException as e:
            raise e
        except Exception as e:
            logger.error("%s", e)
            raise HTTPException(status_code=500, detail="Failed to delete device")

    # === NEW: для auth_service ===
    def findByDeviceId(self, device_id: str, org_id: str) -> DevicePublic | None:
        return self.repo.findByDeviceId(device_id, org_id)

    def countByOrg(self, org_id: str) -> int:
        return self.repo.countByOrg(org_id)
