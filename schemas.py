from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class Devices(BaseModel):
    user_id: Optional[Union[int, float]]=None
    device_name: str
    device_model: Optional[str]=None
    registration_token: Optional[str]=None
    status: Optional[str]=None
    battery_level: Optional[Union[int, float]]=None
    last_seen_dt: Optional[Any]=None
    registered_at_dt: Optional[Any]=None


class ReadDevices(BaseModel):
    user_id: Optional[Union[int, float]]=None
    device_name: str
    device_model: Optional[str]=None
    registration_token: Optional[str]=None
    status: Optional[str]=None
    battery_level: Optional[Union[int, float]]=None
    last_seen_dt: Optional[Any]=None
    registered_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Geofences(BaseModel):
    device_id: Optional[Union[int, float]]=None
    latitude: float
    longitude: float
    radius_meters: int
    is_active: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadGeofences(BaseModel):
    device_id: Optional[Union[int, float]]=None
    latitude: float
    longitude: float
    radius_meters: int
    is_active: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class GuardianAlerts(BaseModel):
    device_id: Optional[Union[int, float]]=None
    alert_type: str
    message: Optional[str]=None
    is_sent: Optional[Union[int, float]]=None
    sent_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None


class ReadGuardianAlerts(BaseModel):
    device_id: Optional[Union[int, float]]=None
    alert_type: str
    message: Optional[str]=None
    is_sent: Optional[Union[int, float]]=None
    sent_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class LocationPings(BaseModel):
    device_id: Optional[Union[int, float]]=None
    latitude: float
    longitude: float
    resolved_address: Optional[str]=None
    accuracy_meters: Optional[Union[int, float]]=None
    pinged_at_dt: Optional[Any]=None


class ReadLocationPings(BaseModel):
    device_id: Optional[Union[int, float]]=None
    latitude: float
    longitude: float
    resolved_address: Optional[str]=None
    accuracy_meters: Optional[Union[int, float]]=None
    pinged_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class RemoteCommands(BaseModel):
    device_id: Optional[Union[int, float]]=None
    command_type: str
    issued_by_user_id: Optional[Union[int, float]]=None
    status: Optional[str]=None
    issued_at_dt: Optional[Any]=None
    executed_at_dt: Optional[Any]=None


class ReadRemoteCommands(BaseModel):
    device_id: Optional[Union[int, float]]=None
    command_type: str
    issued_by_user_id: Optional[Union[int, float]]=None
    status: Optional[str]=None
    issued_at_dt: Optional[Any]=None
    executed_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class UserProfiles(BaseModel):
    user_id: Optional[Union[int, float]]=None
    mobile_number: Optional[str]=None
    unique_user_id: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadUserProfiles(BaseModel):
    user_id: Optional[Union[int, float]]=None
    mobile_number: Optional[str]=None
    unique_user_id: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostLocationPings(BaseModel):
    device_id: Optional[Union[int, float]]=None
    latitude: Any = Field(...)
    longitude: Any = Field(...)
    resolved_address: Optional[str]=None
    accuracy_meters: Optional[Union[int, float]]=None
    pinged_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutLocationPingsId(BaseModel):
    id: str = Field(..., max_length=100)
    device_id: Optional[Union[int, float]]=None
    latitude: Any = Field(...)
    longitude: Any = Field(...)
    resolved_address: Optional[str]=None
    accuracy_meters: Optional[Union[int, float]]=None
    pinged_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUserProfiles(BaseModel):
    user_id: Optional[Union[int, float]]=None
    mobile_number: Optional[str]=None
    unique_user_id: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUserProfilesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    mobile_number: Optional[str]=None
    unique_user_id: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostGeofences(BaseModel):
    device_id: Optional[Union[int, float]]=None
    latitude: Any = Field(...)
    longitude: Any = Field(...)
    radius_meters: Union[int, float] = Field(...)
    is_active: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutGeofencesId(BaseModel):
    id: str = Field(..., max_length=100)
    device_id: Optional[Union[int, float]]=None
    latitude: Any = Field(...)
    longitude: Any = Field(...)
    radius_meters: Union[int, float] = Field(...)
    is_active: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostDevices(BaseModel):
    user_id: Optional[Union[int, float]]=None
    device_name: str = Field(..., max_length=255)
    device_model: Optional[str]=None
    registration_token: Optional[str]=None
    status: Optional[str]=None
    battery_level: Optional[Union[int, float]]=None
    last_seen_dt: Optional[str]=None
    registered_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostGuardianAlerts(BaseModel):
    device_id: Optional[Union[int, float]]=None
    alert_type: str = Field(..., max_length=50)
    message: Optional[str]=None
    is_sent: Optional[Union[int, float]]=None
    sent_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutGuardianAlertsId(BaseModel):
    id: str = Field(..., max_length=100)
    device_id: Optional[Union[int, float]]=None
    alert_type: str = Field(..., max_length=50)
    message: Optional[str]=None
    is_sent: Optional[Union[int, float]]=None
    sent_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostRemoteCommands(BaseModel):
    device_id: Optional[Union[int, float]]=None
    command_type: str = Field(..., max_length=50)
    issued_by_user_id: Optional[Union[int, float]]=None
    status: Optional[str]=None
    issued_at_dt: Optional[str]=None
    executed_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutRemoteCommandsId(BaseModel):
    id: str = Field(..., max_length=100)
    device_id: Optional[Union[int, float]]=None
    command_type: str = Field(..., max_length=50)
    issued_by_user_id: Optional[Union[int, float]]=None
    status: Optional[str]=None
    issued_at_dt: Optional[str]=None
    executed_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutDevicesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    device_name: str = Field(..., max_length=255)
    device_model: Optional[str]=None
    registration_token: Optional[str]=None
    status: Optional[str]=None
    battery_level: Optional[Union[int, float]]=None
    last_seen_dt: Optional[str]=None
    registered_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetLocationPingsIdQueryParams(BaseModel):
    """Query parameter validation for get_location_pings_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteLocationPingsIdQueryParams(BaseModel):
    """Query parameter validation for delete_location_pings_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUserProfilesIdQueryParams(BaseModel):
    """Query parameter validation for get_user_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUserProfilesIdQueryParams(BaseModel):
    """Query parameter validation for delete_user_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetGeofencesIdQueryParams(BaseModel):
    """Query parameter validation for get_geofences_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetDevicesIdQueryParams(BaseModel):
    """Query parameter validation for get_devices_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetGuardianAlertsIdQueryParams(BaseModel):
    """Query parameter validation for get_guardian_alerts_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteGuardianAlertsIdQueryParams(BaseModel):
    """Query parameter validation for delete_guardian_alerts_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetRemoteCommandsIdQueryParams(BaseModel):
    """Query parameter validation for get_remote_commands_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteGeofencesIdQueryParams(BaseModel):
    """Query parameter validation for delete_geofences_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteDevicesIdQueryParams(BaseModel):
    """Query parameter validation for delete_devices_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteRemoteCommandsIdQueryParams(BaseModel):
    """Query parameter validation for delete_remote_commands_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
