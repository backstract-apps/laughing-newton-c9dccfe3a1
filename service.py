from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_remote_commands(
    request: Request,
    db: Session,
):

    query = db.query(models.RemoteCommands)

    remote_commands_all = query.all()
    remote_commands_all = (
        [new_data.to_dict() for new_data in remote_commands_all]
        if remote_commands_all
        else remote_commands_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"remote_commands_all": remote_commands_all},
    }
    return res


async def get_geofences(
    request: Request,
    db: Session,
):

    query = db.query(models.Geofences)

    geofences_all = query.all()
    geofences_all = (
        [new_data.to_dict() for new_data in geofences_all]
        if geofences_all
        else geofences_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"geofences_all": geofences_all},
    }
    return res


async def get_devices(
    request: Request,
    db: Session,
):

    query = db.query(models.Devices)

    devices_all = query.all()
    devices_all = (
        [new_data.to_dict() for new_data in devices_all] if devices_all else devices_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"devices_all": devices_all},
    }
    return res


async def get_location_pings(
    request: Request,
    db: Session,
):

    query = db.query(models.LocationPings)

    location_pings_all = query.all()
    location_pings_all = (
        [new_data.to_dict() for new_data in location_pings_all]
        if location_pings_all
        else location_pings_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"location_pings_all": location_pings_all},
    }
    return res


async def get_location_pings_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.LocationPings)
    query = query.filter(and_(models.LocationPings.id == id))

    location_pings_one = query.first()

    location_pings_one = (
        (
            location_pings_one.to_dict()
            if hasattr(location_pings_one, "to_dict")
            else vars(location_pings_one)
        )
        if location_pings_one
        else location_pings_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"location_pings_one": location_pings_one},
    }
    return res


async def post_location_pings(
    request: Request,
    db: Session,
    raw_data: schemas.PostLocationPings,
):
    device_id: Union[int, float] = raw_data.device_id
    latitude: float = raw_data.latitude
    longitude: float = raw_data.longitude
    resolved_address: str = raw_data.resolved_address
    accuracy_meters: Union[int, float] = raw_data.accuracy_meters
    pinged_at_dt: str = convert_to_datetime(raw_data.pinged_at_dt)

    record_to_be_added = {
        "latitude": latitude,
        "device_id": device_id,
        "longitude": longitude,
        "pinged_at_dt": pinged_at_dt,
        "accuracy_meters": accuracy_meters,
        "resolved_address": resolved_address,
    }
    new_location_pings = models.LocationPings(**record_to_be_added)
    db.add(new_location_pings)
    db.commit()
    db.refresh(new_location_pings)
    location_pings_inserted_record = new_location_pings.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"location_pings_inserted_record": location_pings_inserted_record},
    }
    return res


async def put_location_pings_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutLocationPingsId,
):
    id: str = raw_data.id
    device_id: Union[int, float] = raw_data.device_id
    latitude: float = raw_data.latitude
    longitude: float = raw_data.longitude
    resolved_address: str = raw_data.resolved_address
    accuracy_meters: Union[int, float] = raw_data.accuracy_meters
    pinged_at_dt: str = convert_to_datetime(raw_data.pinged_at_dt)

    query = db.query(models.LocationPings)
    query = query.filter(and_(models.LocationPings.id == id))
    location_pings_edited_record = query.first()

    if location_pings_edited_record:
        for key, value in {
            "id": id,
            "latitude": latitude,
            "device_id": device_id,
            "longitude": longitude,
            "pinged_at_dt": pinged_at_dt,
            "accuracy_meters": accuracy_meters,
            "resolved_address": resolved_address,
        }.items():
            setattr(location_pings_edited_record, key, value)

        db.commit()

        db.refresh(location_pings_edited_record)

        location_pings_edited_record = (
            location_pings_edited_record.to_dict()
            if hasattr(location_pings_edited_record, "to_dict")
            else vars(location_pings_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"location_pings_edited_record": location_pings_edited_record},
    }
    return res


async def delete_location_pings_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.LocationPings)
    query = query.filter(and_(models.LocationPings.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        location_pings_deleted = record_to_delete.to_dict()
    else:
        location_pings_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"location_pings_deleted": location_pings_deleted},
    }
    return res


async def get_user_profiles(
    request: Request,
    db: Session,
):

    query = db.query(models.UserProfiles)

    user_profiles_all = query.all()
    user_profiles_all = (
        [new_data.to_dict() for new_data in user_profiles_all]
        if user_profiles_all
        else user_profiles_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_all": user_profiles_all},
    }
    return res


async def get_user_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserProfiles)
    query = query.filter(and_(models.UserProfiles.id == id))

    user_profiles_one = query.first()

    user_profiles_one = (
        (
            user_profiles_one.to_dict()
            if hasattr(user_profiles_one, "to_dict")
            else vars(user_profiles_one)
        )
        if user_profiles_one
        else user_profiles_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_one": user_profiles_one},
    }
    return res


async def post_user_profiles(
    request: Request,
    db: Session,
    raw_data: schemas.PostUserProfiles,
):
    user_id: Union[int, float] = raw_data.user_id
    mobile_number: str = raw_data.mobile_number
    unique_user_id: str = raw_data.unique_user_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "created_at_dt": created_at_dt,
        "mobile_number": mobile_number,
        "unique_user_id": unique_user_id,
    }
    new_user_profiles = models.UserProfiles(**record_to_be_added)
    db.add(new_user_profiles)
    db.commit()
    db.refresh(new_user_profiles)
    user_profiles_inserted_record = new_user_profiles.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_inserted_record": user_profiles_inserted_record},
    }
    return res


async def put_user_profiles_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUserProfilesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    mobile_number: str = raw_data.mobile_number
    unique_user_id: str = raw_data.unique_user_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.UserProfiles)
    query = query.filter(and_(models.UserProfiles.id == id))
    user_profiles_edited_record = query.first()

    if user_profiles_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "created_at_dt": created_at_dt,
            "mobile_number": mobile_number,
            "unique_user_id": unique_user_id,
        }.items():
            setattr(user_profiles_edited_record, key, value)

        db.commit()

        db.refresh(user_profiles_edited_record)

        user_profiles_edited_record = (
            user_profiles_edited_record.to_dict()
            if hasattr(user_profiles_edited_record, "to_dict")
            else vars(user_profiles_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_edited_record": user_profiles_edited_record},
    }
    return res


async def delete_user_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserProfiles)
    query = query.filter(and_(models.UserProfiles.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        user_profiles_deleted = record_to_delete.to_dict()
    else:
        user_profiles_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_deleted": user_profiles_deleted},
    }
    return res


async def get_geofences_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Geofences)
    query = query.filter(and_(models.Geofences.id == id))

    geofences_one = query.first()

    geofences_one = (
        (
            geofences_one.to_dict()
            if hasattr(geofences_one, "to_dict")
            else vars(geofences_one)
        )
        if geofences_one
        else geofences_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"geofences_one": geofences_one},
    }
    return res


async def get_devices_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Devices)
    query = query.filter(and_(models.Devices.id == id))

    devices_one = query.first()

    devices_one = (
        (
            devices_one.to_dict()
            if hasattr(devices_one, "to_dict")
            else vars(devices_one)
        )
        if devices_one
        else devices_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"devices_one": devices_one},
    }
    return res


async def post_geofences(
    request: Request,
    db: Session,
    raw_data: schemas.PostGeofences,
):
    device_id: Union[int, float] = raw_data.device_id
    latitude: float = raw_data.latitude
    longitude: float = raw_data.longitude
    radius_meters: Union[int, float] = raw_data.radius_meters
    is_active: Union[int, float] = raw_data.is_active
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "latitude": latitude,
        "device_id": device_id,
        "is_active": is_active,
        "longitude": longitude,
        "created_at_dt": created_at_dt,
        "radius_meters": radius_meters,
    }
    new_geofences = models.Geofences(**record_to_be_added)
    db.add(new_geofences)
    db.commit()
    db.refresh(new_geofences)
    geofences_inserted_record = new_geofences.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"geofences_inserted_record": geofences_inserted_record},
    }
    return res


async def put_geofences_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutGeofencesId,
):
    id: str = raw_data.id
    device_id: Union[int, float] = raw_data.device_id
    latitude: float = raw_data.latitude
    longitude: float = raw_data.longitude
    radius_meters: Union[int, float] = raw_data.radius_meters
    is_active: Union[int, float] = raw_data.is_active
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Geofences)
    query = query.filter(and_(models.Geofences.id == id))
    geofences_edited_record = query.first()

    if geofences_edited_record:
        for key, value in {
            "id": id,
            "latitude": latitude,
            "device_id": device_id,
            "is_active": is_active,
            "longitude": longitude,
            "created_at_dt": created_at_dt,
            "radius_meters": radius_meters,
        }.items():
            setattr(geofences_edited_record, key, value)

        db.commit()

        db.refresh(geofences_edited_record)

        geofences_edited_record = (
            geofences_edited_record.to_dict()
            if hasattr(geofences_edited_record, "to_dict")
            else vars(geofences_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"geofences_edited_record": geofences_edited_record},
    }
    return res


async def post_devices(
    request: Request,
    db: Session,
    raw_data: schemas.PostDevices,
):
    user_id: Union[int, float] = raw_data.user_id
    device_name: str = raw_data.device_name
    device_model: str = raw_data.device_model
    registration_token: str = raw_data.registration_token
    status: str = raw_data.status
    battery_level: Union[int, float] = raw_data.battery_level
    last_seen_dt: str = convert_to_datetime(raw_data.last_seen_dt)
    registered_at_dt: str = convert_to_datetime(raw_data.registered_at_dt)

    record_to_be_added = {
        "status": status,
        "user_id": user_id,
        "device_name": device_name,
        "device_model": device_model,
        "last_seen_dt": last_seen_dt,
        "battery_level": battery_level,
        "registered_at_dt": registered_at_dt,
        "registration_token": registration_token,
    }
    new_devices = models.Devices(**record_to_be_added)
    db.add(new_devices)
    db.commit()
    db.refresh(new_devices)
    devices_inserted_record = new_devices.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"devices_inserted_record": devices_inserted_record},
    }
    return res


async def get_guardian_alerts(
    request: Request,
    db: Session,
):

    query = db.query(models.GuardianAlerts)

    guardian_alerts_all = query.all()
    guardian_alerts_all = (
        [new_data.to_dict() for new_data in guardian_alerts_all]
        if guardian_alerts_all
        else guardian_alerts_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"guardian_alerts_all": guardian_alerts_all},
    }
    return res


async def get_guardian_alerts_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.GuardianAlerts)
    query = query.filter(and_(models.GuardianAlerts.id == id))

    guardian_alerts_one = query.first()

    guardian_alerts_one = (
        (
            guardian_alerts_one.to_dict()
            if hasattr(guardian_alerts_one, "to_dict")
            else vars(guardian_alerts_one)
        )
        if guardian_alerts_one
        else guardian_alerts_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"guardian_alerts_one": guardian_alerts_one},
    }
    return res


async def post_guardian_alerts(
    request: Request,
    db: Session,
    raw_data: schemas.PostGuardianAlerts,
):
    device_id: Union[int, float] = raw_data.device_id
    alert_type: str = raw_data.alert_type
    message: str = raw_data.message
    is_sent: Union[int, float] = raw_data.is_sent
    sent_at_dt: str = convert_to_datetime(raw_data.sent_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "is_sent": is_sent,
        "message": message,
        "device_id": device_id,
        "alert_type": alert_type,
        "sent_at_dt": sent_at_dt,
        "created_at_dt": created_at_dt,
    }
    new_guardian_alerts = models.GuardianAlerts(**record_to_be_added)
    db.add(new_guardian_alerts)
    db.commit()
    db.refresh(new_guardian_alerts)
    guardian_alerts_inserted_record = new_guardian_alerts.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"guardian_alerts_inserted_record": guardian_alerts_inserted_record},
    }
    return res


async def put_guardian_alerts_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutGuardianAlertsId,
):
    id: str = raw_data.id
    device_id: Union[int, float] = raw_data.device_id
    alert_type: str = raw_data.alert_type
    message: str = raw_data.message
    is_sent: Union[int, float] = raw_data.is_sent
    sent_at_dt: str = convert_to_datetime(raw_data.sent_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.GuardianAlerts)
    query = query.filter(and_(models.GuardianAlerts.id == id))
    guardian_alerts_edited_record = query.first()

    if guardian_alerts_edited_record:
        for key, value in {
            "id": id,
            "is_sent": is_sent,
            "message": message,
            "device_id": device_id,
            "alert_type": alert_type,
            "sent_at_dt": sent_at_dt,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(guardian_alerts_edited_record, key, value)

        db.commit()

        db.refresh(guardian_alerts_edited_record)

        guardian_alerts_edited_record = (
            guardian_alerts_edited_record.to_dict()
            if hasattr(guardian_alerts_edited_record, "to_dict")
            else vars(guardian_alerts_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"guardian_alerts_edited_record": guardian_alerts_edited_record},
    }
    return res


async def delete_guardian_alerts_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.GuardianAlerts)
    query = query.filter(and_(models.GuardianAlerts.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        guardian_alerts_deleted = record_to_delete.to_dict()
    else:
        guardian_alerts_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"guardian_alerts_deleted": guardian_alerts_deleted},
    }
    return res


async def get_remote_commands_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.RemoteCommands)
    query = query.filter(and_(models.RemoteCommands.id == id))

    remote_commands_one = query.first()

    remote_commands_one = (
        (
            remote_commands_one.to_dict()
            if hasattr(remote_commands_one, "to_dict")
            else vars(remote_commands_one)
        )
        if remote_commands_one
        else remote_commands_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"remote_commands_one": remote_commands_one},
    }
    return res


async def post_remote_commands(
    request: Request,
    db: Session,
    raw_data: schemas.PostRemoteCommands,
):
    device_id: Union[int, float] = raw_data.device_id
    command_type: str = raw_data.command_type
    issued_by_user_id: Union[int, float] = raw_data.issued_by_user_id
    status: str = raw_data.status
    issued_at_dt: str = convert_to_datetime(raw_data.issued_at_dt)
    executed_at_dt: str = convert_to_datetime(raw_data.executed_at_dt)

    record_to_be_added = {
        "status": status,
        "device_id": device_id,
        "command_type": command_type,
        "issued_at_dt": issued_at_dt,
        "executed_at_dt": executed_at_dt,
        "issued_by_user_id": issued_by_user_id,
    }
    new_remote_commands = models.RemoteCommands(**record_to_be_added)
    db.add(new_remote_commands)
    db.commit()
    db.refresh(new_remote_commands)
    remote_commands_inserted_record = new_remote_commands.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"remote_commands_inserted_record": remote_commands_inserted_record},
    }
    return res


async def delete_geofences_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Geofences)
    query = query.filter(and_(models.Geofences.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        geofences_deleted = record_to_delete.to_dict()
    else:
        geofences_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"geofences_deleted": geofences_deleted},
    }
    return res


async def put_remote_commands_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutRemoteCommandsId,
):
    id: str = raw_data.id
    device_id: Union[int, float] = raw_data.device_id
    command_type: str = raw_data.command_type
    issued_by_user_id: Union[int, float] = raw_data.issued_by_user_id
    status: str = raw_data.status
    issued_at_dt: str = convert_to_datetime(raw_data.issued_at_dt)
    executed_at_dt: str = convert_to_datetime(raw_data.executed_at_dt)

    query = db.query(models.RemoteCommands)
    query = query.filter(and_(models.RemoteCommands.id == id))
    remote_commands_edited_record = query.first()

    if remote_commands_edited_record:
        for key, value in {
            "id": id,
            "status": status,
            "device_id": device_id,
            "command_type": command_type,
            "issued_at_dt": issued_at_dt,
            "executed_at_dt": executed_at_dt,
            "issued_by_user_id": issued_by_user_id,
        }.items():
            setattr(remote_commands_edited_record, key, value)

        db.commit()

        db.refresh(remote_commands_edited_record)

        remote_commands_edited_record = (
            remote_commands_edited_record.to_dict()
            if hasattr(remote_commands_edited_record, "to_dict")
            else vars(remote_commands_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"remote_commands_edited_record": remote_commands_edited_record},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """qL8EaoO-wTtdwRwRUTbfuiEvxox_kXEDhOeJFQSZsB8="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def put_devices_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutDevicesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    device_name: str = raw_data.device_name
    device_model: str = raw_data.device_model
    registration_token: str = raw_data.registration_token
    status: str = raw_data.status
    battery_level: Union[int, float] = raw_data.battery_level
    last_seen_dt: str = convert_to_datetime(raw_data.last_seen_dt)
    registered_at_dt: str = convert_to_datetime(raw_data.registered_at_dt)

    query = db.query(models.Devices)
    query = query.filter(and_(models.Devices.id == id))
    devices_edited_record = query.first()

    if devices_edited_record:
        for key, value in {
            "id": id,
            "status": status,
            "user_id": user_id,
            "device_name": device_name,
            "device_model": device_model,
            "last_seen_dt": last_seen_dt,
            "battery_level": battery_level,
            "registered_at_dt": registered_at_dt,
            "registration_token": registration_token,
        }.items():
            setattr(devices_edited_record, key, value)

        db.commit()

        db.refresh(devices_edited_record)

        devices_edited_record = (
            devices_edited_record.to_dict()
            if hasattr(devices_edited_record, "to_dict")
            else vars(devices_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"devices_edited_record": devices_edited_record},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJhcHVydmEuc21yaXRpK2NhbXBhaWduQG1heXNvbi5kZXYiLCAidXNlcl9pZCI6ICIxMGViODg5ODBkNDA0OGFjOGFmNjA5NThhMTAyOTcxYSIsICJvcmdfaWQiOiAiTkEiLCAic3RhdGUiOiAic2lnbnVwIiwgInJvbGVfbmFtZSI6ICJOQSIsICJyb2xlX2lkIjogIk5BIiwgInBsYW5faWQiOiAiMTE5IiwgImFjY291bnRfdmVyaWZpZWQiOiAiMSIsICJhY2NvdW50X3N0YXR1cyI6ICIwIiwgInVzZXJfbmFtZSI6ICIxMGViODg5ODBkNDA0OGFjOGFmNjA5NThhMTAyOTcxYSIsICJzaWdudXBfcXVlc3Rpb24iOiAzLCAidG9rZW5fbGltaXQiOiBudWxsLCAidG9rZW5fdHlwZSI6ICJhY2Nlc3MiLCAiZXhwIjogMTc4NTgzMDQ5NCwgImV4cGlyeV90aW1lIjogMTc4NTgzMDQ5NH1CjMLYdXUrtCs-zIj0F2sYSlqW2qfvD2JegsoZtZZS_IuClwBzZ1VPoKz7kFRmy2bRxX9YhToM-LLNGA4I2zcP",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_291b3306703f489eb0fd86d3c33262c6",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def delete_devices_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Devices)
    query = query.filter(and_(models.Devices.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        devices_deleted = record_to_delete.to_dict()
    else:
        devices_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"devices_deleted": devices_deleted},
    }
    return res


async def delete_remote_commands_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.RemoteCommands)
    query = query.filter(and_(models.RemoteCommands.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        remote_commands_deleted = record_to_delete.to_dict()
    else:
        remote_commands_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"remote_commands_deleted": remote_commands_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """qL8EaoO-wTtdwRwRUTbfuiEvxox_kXEDhOeJFQSZsB8="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """qL8EaoO-wTtdwRwRUTbfuiEvxox_kXEDhOeJFQSZsB8=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
