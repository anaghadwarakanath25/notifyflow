from typing import Annotated

from fastapi import Depends

from notify_flow.core.config import Settings, get_settings

SettingsDep = Annotated[Settings, Depends(get_settings)]
