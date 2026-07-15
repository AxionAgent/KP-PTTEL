from fastapi import APIRouter, HTTPException, Depends
from app.core.supabase_client import get_supabase
from app.models.user import RegisterRequest, PendingRegisterResponse, MeResponse, PublicUser
from app.core.deps import get_current_user
from app.utils.activity import log_activity
from app.utils.user_normalize import api_role_to_db, api_status_to_db, phone_to_db

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=201, response_model=PendingRegisterResponse)
async def register(body: RegisterRequest):
    # Gunakan service_role=True untuk membuat user (admin privileges)
    supabase = get_supabase()

    # Validasi Input
    if not all([body.fullName, body.email, body.department, body.employeeId, body.phone, body.password]):
        raise HTTPException(400, "All fields are required.")

    # Cek apakah email sudah ada di public.users
    existing_user = supabase.table("users").select("id").eq("email", body.email.strip().lower()).execute()
    if existing_user.data:
        raise HTTPException(409, "Email already registered.")

    # Buat User di Supabase Auth
    try:
        auth_user = supabase.auth.admin.create_user({
            "email": body.email.strip().lower(),
            "password": body.password,
            "email_confirm": True,  # Anggap terverifikasi karena approval-nya lewat admin
            "user_metadata": {"full_name": body.fullName.strip()},
        })
    except Exception as e:
        raise HTTPException(400, f"Failed to create auth user: {str(e)}")

    user_id = auth_user.user.id

    # Semua pendaftaran baru SELALU berstatus "pending" dengan role "user".
    # Tidak ada lagi kode rahasia untuk langsung jadi admin/superuser —
    # kenaikan role hanya bisa dilakukan Superuser lewat PUT /users/{id}
    # setelah akunnya disetujui (lihat app/routers/users.py).
    try:
        user_row = supabase.table("users").insert({
            "auth_uid": user_id,  # UUID dari Supabase Auth, id bigint tetap auto-increment
            "full_name": body.fullName.strip(),
            "email": body.email.strip().lower(),
            "employee_id": body.employeeId.strip(),
            "department": body.department.strip(),
            "phone": phone_to_db(body.phone),
            "role": api_role_to_db("user"),
            "status": api_status_to_db("pending"),
        }).execute().data[0]
    except Exception as e:
        # Rollback: kalau insert ke public.users gagal, jangan tinggalkan
        # akun Auth yatim piatu tanpa profil.
        supabase.auth.admin.delete_user(user_id)
        raise HTTPException(400, f"Failed to create user profile: {str(e)}")

    log_activity(
        type="Created",
        title="Registration",
        description=f"{user_row['full_name']} pending approval",
        user_name=user_row["full_name"],
    )
    return PendingRegisterResponse(pending=True, message="Awaiting admin approval.")


@router.get("/me", response_model=MeResponse)
async def me(current_user: PublicUser = Depends(get_current_user)):
    return MeResponse(user=current_user)

# Login, forgot-password, dan reset-password TIDAK ADA di sini.
# Ketiganya ditangani langsung oleh Supabase Auth dari frontend:
#   - login            -> supabase.auth.signInWithPassword()
#   - forgot password  -> supabase.auth.resetPasswordForEmail()
#   - reset password   -> supabase.auth.updateUser({ password })
# Lihat src/services/authService.js.
