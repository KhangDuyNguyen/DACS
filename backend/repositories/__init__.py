"""
Repositories — chỉ chứa SQL queries.
KHÔNG có business logic, KHÔNG raise HTTPException.

Convention:
    - Mọi function nhận `conn` (connection) hoặc tự `with get_conn()` bên trong.
    - Trả None nếu không tìm thấy, không raise.
    - Service layer (../services) sẽ wrap với business rules + raise HTTPException.
"""
