from fastapi import APIRouter, Depends, HTTPException

from app.core.deps import require_admin
from app.core.security import validate_password_strength
from app.core.supabase_client import get_supabase
from app.models.user import PublicUser, UpdateUserRequest
from app.utils.activity import log_activity
from app.utils.user_normalize import (
    api_role_to_db,
    api_status_to_db,
    phone_to_db,
    row_to_public_user,
    superuser_exists,
)

router = APIRouter(prefix="/users", tags=["users"])

APPROVED_DB = api_status_to_db("approved")  # 1
PENDING_DB = api_status_to_db("pending")    # 0


@router.get("")
async def list_users(requester: PublicUser = Depends(require_admin)):
    supabase = get_supabase()
    res = (
        supabase.table("users")
        .select("*")
        .eq("status", APPROVED_DB)
        .order("id", desc=True)
        .execute()
    )
    return {"users": [row_to_public_user(r) for r in res.data]}


@router.get("/pending")
async def list_pending_users(requester: PublicUser = Depends(require_admin)):
    supabase = get_supabase()
    res = (
        supabase.table("users")
        .select("*")
        .eq("status", PENDING_DB)
        .order("id", desc=False)
        .execute()
    )
    return {"users": [row_to_public_user(r) for r in res.data]}


@router.post("/{user_id}/approve")
async def approve_user(user_id: int, requester: PublicUser = Depends(require_admin)):
    supabase = get_supabase()
    existing = supabase.table("users").select("*").eq("id", user_id).limit(1).execute()
    if not existing.data:
        raise HTTPException(404, "Request not found.")

    # Approve HANYA mengubah status, bukan role. User yang di-approve
    # tetap role "user" sampai ada Superuser yang mempromosikannya.
    supabase.table("users").update({"status": APPROVED_DB}).eq("id", user_id).execute()
    updated = supabase.table("users").select("*").eq("id", user_id).limit(1).execute()

    log_activity(
        type="Updated",
        title="Registration approved",
        description=f"{requester.name} approved {existing.data[0]['full_name']}'s account request",
        user_name=requester.name,
    )
    return {"user": row_to_public_user(updated.data[0])}


@router.post("/{user_id}/decline")
async def decline_user(user_id: int, requester: PublicUser = Depends(require_admin)):
    supabase = get_supabase()
    existing = (
        supabase.table("users")
        .select("*")
        .eq("id", user_id)
        .eq("status", PENDING_DB)
        .limit(1)
        .execute()
    )
    if not existing.data:
        raise HTTPException(404, "Request not found.")

    supabase.table("users").delete().eq("id", user_id).execute()
    # Bersihkan juga akun Supabase Auth-nya (pakai auth_uid, BUKAN id
    # bigint) supaya email bisa dipakai daftar ulang dan tidak ada
    # akun Auth yatim piatu.
    auth_uid = existing.data[0].get("auth_uid")
    if auth_uid:
        try:
            supabase.auth.admin.delete_user(auth_uid)
        except Exception:
            pass

    log_activity(
        type="Deleted",
        title="Registration declined",
        description=f"{requester.name} declined {existing.data[0]['full_name']}'s account request",
        user_name=requester.name,
    )
    return {"success": True}


@router.put("/{user_id}")
async def update_user(user_id: int, body: UpdateUserRequest, requester: PublicUser = Depends(require_admin)):
    supabase = get_supabase()
    existing_res = supabase.table("users").select("*").eq("id", user_id).limit(1).execute()
    if not existing_res.data:
        raise HTTPException(404, "User not found.")
    existing = existing_res.data[0]
    target = row_to_public_user(existing)

    # Admin (bukan Superuser) tidak boleh menyentuh akun Superuser sama
    # sekali lewat endpoint ini — baik ubah data maupun ubah role-nya.
    if requester.role == "admin" and target.role == "superuser":
        raise HTTPException(403, "Admins cannot modify a Superuser account.")

    # Perubahan ROLE (user <-> admin <-> superuser) HANYA boleh
    # dilakukan Superuser. Admin biasa sama sekali tidak boleh mengubah
    # role siapa pun, termasuk mempromosikan user jadi admin.
    if body.role and body.role != target.role:
        if requester.role != "superuser":
            raise HTTPException(403, "Only a Superuser can change a user's role.")

        # Superuser tidak boleh mengunci diri sendiri keluar dengan
        # mengubah role akun sendiri lewat endpoint ini.
        if target.id == requester.id:
            raise HTTPException(400, "You cannot change your own role.")

        # Sistem cuma boleh punya SATU Superuser aktif.
        if body.role == "superuser" and superuser_exists(supabase, exclude_id=target.id):
            raise HTTPException(
                409,
                "A Superuser account already exists. Demote or transfer the existing Superuser first.",
            )

    # Semua panggilan ke Supabase Auth Admin API pakai auth_uid (UUID),
    # BUKAN id bigint kita sendiri — dua ID ini berbeda ruang.
    auth_uid = existing.get("auth_uid")
    if not auth_uid and (body.password or (body.email and body.email.strip().lower() != existing["email"])):
        raise HTTPException(400, "This user has no linked Supabase Auth account.")

    # Update password lewat Supabase Auth (bukan hash lokal lagi).
    if body.password:
        password_error = validate_password_strength(body.password)
        if password_error:
            raise HTTPException(400, password_error)
        try:
            supabase.auth.admin.update_user_by_id(auth_uid, {"password": body.password})
        except Exception as e:
            raise HTTPException(400, f"Failed to update password: {str(e)}")

    # Kalau email berubah, sinkronkan juga ke Supabase Auth supaya user
    # tetap bisa login dengan email barunya.
    new_email = body.email.strip().lower() if body.email else None
    if new_email and new_email != existing["email"]:
        try:
            supabase.auth.admin.update_user_by_id(auth_uid, {"email": new_email})
        except Exception as e:
            raise HTTPException(400, f"Failed to update auth email: {str(e)}")

    update_payload = {
        "full_name": (body.fullName or "").strip() or existing["full_name"],
        "department": (body.department.strip() if body.department is not None else existing["department"]),
        "employee_id": (body.employeeId.strip() if body.employeeId is not None else existing["employee_id"]),
        "email": new_email or existing["email"],
        "role": api_role_to_db(body.role) if body.role in ("superuser", "admin", "user") else existing["role"],
    }
    if body.phone is not None:
        update_payload["phone"] = phone_to_db(body.phone)

    supabase.table("users").update(update_payload).eq("id", user_id).execute()
    updated = supabase.table("users").select("*").eq("id", user_id).limit(1).execute()

    log_activity(
        type="Updated",
        title="User updated",
        description=f"{requester.name} updated {target.name}'s account",
        user_name=requester.name,
    )
    return {"user": row_to_public_user(updated.data[0])}


@router.delete("/{user_id}")
async def delete_user(user_id: int, requester: PublicUser = Depends(require_admin)):
    if user_id == requester.id:
        raise HTTPException(400, "You cannot delete your own account.")

    supabase = get_supabase()
    existing = supabase.table("users").select("*").eq("id", user_id).limit(1).execute()
    if not existing.data:
        raise HTTPException(404, "User not found.")

    target = row_to_public_user(existing.data[0])
    if requester.role == "admin" and target.role == "superuser":
        raise HTTPException(403, "Admins cannot delete a Superuser account.")

    supabase.table("users").delete().eq("id", user_id).execute()
    auth_uid = existing.data[0].get("auth_uid")
    if auth_uid:
        try:
            supabase.auth.admin.delete_user(auth_uid)
        except Exception:
            pass

    log_activity(
        type="Deleted",
        title="User deleted",
        description=f"{requester.name} deleted {target.name}'s account ({target.role})",
        user_name=requester.name,
    )
    return {"success": True}
