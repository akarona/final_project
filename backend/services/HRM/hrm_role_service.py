# 권한 그룹 관리: 만들기·이름 변경·권한 저장·삭제(업무권한관리), 직원 추가·삭제(업무권한사용자관리)
# 바꿀 때마다 같은 저장에서 권한 변경 이력(hrm_perm_log)을 남긴다

from fastapi import Depends, HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from config.database import get_db
from models.HRM.hrm_user_models import Role, RolePermission, User
from services.HRM.hrm_comm_service import INVALID_REQUEST, NO_ROLE, commit_or_409, flush_or_409, perm_log
from services.HRM.hrm_perm_service import FUNC_CD, SUB_VIEW_MENU, SUB_VIEW_ONLY, read_one_role_perms, read_role_perms
from services.HRM.hrm_user_service import RETIRED, USER_NOT_FOUND

# 이력에 적을 이름. 업무 코드는 DB 의 h_biz_perm_cd 값과 같다
BIZ_NM = {1: "시스템", 2: "재무", 3: "영업", 4: "재고", 5: "회계", 6: "협력사"}
BIZ_NM.update({cd: f"{BIZ_NM[cd - 10]} 서브" for cd in SUB_VIEW_MENU})
FUNC_LABEL = {"VIEW": "조회", "CREATE": "등록", "UPDATE": "변경", "DELETE": "삭제", "PROCESS": "처리"}


# 권한을 이력에 적을 글로 바꾼다. 예: "시스템(조회, 등록) / 영업(조회)". 권한이 없으면 "없음"
def perms_text(perms: dict[int, list[str]] | dict[int, set[str]]) -> str:
    parts = [f"{BIZ_NM.get(biz_cd, biz_cd)}({', '.join(FUNC_LABEL[f] for f in FUNC_CD if f in funcs)})"
             for biz_cd, funcs in sorted(perms.items(), key=lambda p: (p[0] % 10, p[0])) if funcs]   # 업무 바로 뒤에 그 서브
    return " / ".join(parts) or NO_ROLE


DUPLICATE_NAME = "같은 이름의 그룹이 이미 있어요."
ROLE_NOT_FOUND = "권한 그룹을 찾을 수 없어요."


# 등록·변경·삭제·처리를 켜면 조회도 함께 켜진다 (보지 못하는 자료는 고칠 수 없으므로)
def _with_view(funcs: set[str]) -> set[str]:
    return funcs | {"VIEW"} if funcs else funcs


# 그룹 응답(RoleOut) 한 건
def _role_out(role: Role, perms: dict[int, list[str]], user_count: int) -> dict:
    return {"h_role_idx": role.h_role_idx, "h_role_nm": role.h_role_nm, "perms": perms, "user_count": user_count}


class RoleService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def _find(self, h_role_idx: int) -> Role:
        role = await self.db.get(Role, h_role_idx)
        if role is None:
            raise HTTPException(status_code=404, detail=ROLE_NOT_FOUND)
        return role

    async def _user_count(self, h_role_idx: int) -> int:
        return await self.db.scalar(select(func.count()).where(User.h_role_idx == h_role_idx))

    # 이력 한 줄을 저장 대기열에 넣는다. 바꾸는 일과 같은 commit 으로 저장되므로 둘 중 하나만 남는 일이 없다
    def _log(self, log_type: str, by_id: str | None, role_idx: int, role_nm: str,
             before: str | None = None, after: str | None = None, target: User | None = None) -> None:
        self.db.add(perm_log(log_type, by_id, role_idx=role_idx, role_nm=role_nm,
                             before=before, after=after, target=target))

    # 그룹 하나를 DB 에서 다시 읽어 응답으로 만든다
    async def _out(self, h_role_idx: int) -> dict:
        role = await self._find(h_role_idx)
        perms = await read_one_role_perms(self.db, h_role_idx)
        return _role_out(role, perms, await self._user_count(h_role_idx))

    # ── 업무권한관리 ──
    # 모든 그룹과 각 그룹의 권한·인원. 그룹마다 따로 묻지 않고 한 번씩만 조회한다
    async def list_roles(self) -> list[dict]:
        roles = (await self.db.scalars(select(Role).order_by(Role.h_role_idx))).all()
        perms = await read_role_perms(self.db)
        # group_by: 그룹 번호별로 직원 수를 센다
        rows = await self.db.execute(
            select(User.h_role_idx, func.count()).where(User.h_role_idx.is_not(None)).group_by(User.h_role_idx))
        counts = dict(rows.all())
        return [_role_out(r, perms.get(r.h_role_idx, {}), counts.get(r.h_role_idx, 0)) for r in roles]

    async def create(self, h_role_nm: str, regi_id: str | None = None) -> dict:
        role = Role(h_role_nm=h_role_nm, h_role_regi_id=regi_id)
        self.db.add(role)
        await flush_or_409(self.db, DUPLICATE_NAME)       # 이력에 적을 그룹 번호를 먼저 받는다
        self._log("ROLE_CREATE", regi_id, role.h_role_idx, h_role_nm, after=h_role_nm)
        await commit_or_409(self.db, DUPLICATE_NAME)
        await self.db.refresh(role)
        return await self._out(role.h_role_idx)

    async def rename(self, h_role_idx: int, h_role_nm: str, updt_id: str) -> dict:
        role = await self._find(h_role_idx)
        old_nm = role.h_role_nm
        role.h_role_nm = h_role_nm
        if self.db.is_modified(role):     # 이름이 실제로 바뀔 때만 수정자와 이력을 남긴다
            role.h_role_updt_id = updt_id
            self._log("ROLE_RENAME", updt_id, h_role_idx, h_role_nm, before=old_nm, after=h_role_nm)
        await commit_or_409(self.db, DUPLICATE_NAME)
        return await self._out(h_role_idx)

    # 그룹의 권한을 통째로 교체. 저장하면 그 그룹을 가진 직원 모두에게 바로 적용된다
    async def set_perms(self, h_role_idx: int, perms: dict[int, list[str]], me_id: str) -> dict:
        role = await self._find(h_role_idx)
        # 화면이 막아도 여기서 다시 검사한다
        if any(biz_cd in SUB_VIEW_MENU and set(funcs) - {"VIEW"} for biz_cd, funcs in perms.items()):
            raise HTTPException(status_code=400, detail=SUB_VIEW_ONLY)
        wanted = {biz_cd: _with_view(set(funcs)) for biz_cd, funcs in perms.items() if funcs}
        saved = await read_one_role_perms(self.db, h_role_idx)
        # 저장된 것과 같으면 아무것도 쓰지 않는다
        if wanted != {biz_cd: set(funcs) for biz_cd, funcs in saved.items()}:
            # 기존 권한을 모두 지우고 새로 넣는다 (commit 전까지는 확정되지 않음)
            await self.db.execute(delete(RolePermission).where(RolePermission.h_role_idx == h_role_idx))
            for biz_cd, funcs in wanted.items():
                for name in funcs:
                    self.db.add(RolePermission(
                        h_role_idx=h_role_idx, h_biz_perm_cd=biz_cd, h_perm_func_cd=FUNC_CD[name],
                        h_perm_regi_id=me_id))
            # 권한은 다른 표에 있어 그룹 행은 바뀌지 않으므로 수정일시를 직접 넣는다
            role.h_role_updt_id = me_id
            role.h_role_updt_dt = func.now()
            self._log("ROLE_PERMS", me_id, h_role_idx, role.h_role_nm,
                      before=perms_text(saved), after=perms_text(wanted))
        await commit_or_409(self.db, INVALID_REQUEST)
        return await self._out(h_role_idx)

    # 사용자가 있는 그룹은 삭제할 수 없다. 권한 줄은 DB 가 같이 지운다 (ON DELETE CASCADE)
    async def delete(self, h_role_idx: int, me_id: str) -> None:
        role = await self._find(h_role_idx)
        count = await self._user_count(h_role_idx)
        if count:
            raise HTTPException(status_code=409, detail=f"이 그룹을 가진 사용자가 {count}명이라 삭제할 수 없어요.")
        self._log("ROLE_DELETE", me_id, h_role_idx, role.h_role_nm,
                  before=perms_text(await read_one_role_perms(self.db, h_role_idx)))
        await self.db.delete(role)
        await commit_or_409(self.db, INVALID_REQUEST)

    # ── 업무권한사용자관리 ──
    # 요청한 직원들을 읽는다. 본인이 들어 있거나 없는 번호가 있으면 아무도 바꾸지 않고 거절
    async def _targets(self, user_ids: list[int], me_idx: int) -> list[User]:
        ids = set(user_ids)
        if me_idx in ids:
            raise HTTPException(status_code=400, detail="본인 계정의 권한은 바꿀 수 없어요.")
        users = (await self.db.scalars(select(User).where(User.h_user_idx.in_(ids)))).all()
        if len(users) != len(ids):
            raise HTTPException(status_code=404, detail=USER_NOT_FOUND)
        return list(users)

    # 직원들을 그룹에 추가. 한 사람은 그룹이 하나라서, 다른 그룹에 있던 사람은 옮겨진다
    async def add_users(self, h_role_idx: int, user_ids: list[int], me_idx: int, updt_id: str) -> dict:
        role = await self._find(h_role_idx)
        users = await self._targets(user_ids, me_idx)
        if any(u.h_user_stat == RETIRED for u in users):
            raise HTTPException(status_code=400, detail="퇴직한 직원은 추가할 수 없어요.")
        targets = [u for u in users if u.h_role_idx != h_role_idx]      # 이미 있는 사람은 제외
        moved = sum(1 for u in targets if u.h_role_idx is not None)
        names = dict((await self.db.execute(select(Role.h_role_idx, Role.h_role_nm))).all())   # 이전 그룹 이름
        for user in targets:
            self._log("USER_ADD", updt_id, h_role_idx, role.h_role_nm, target=user,
                      before=names.get(user.h_role_idx, NO_ROLE), after=role.h_role_nm)
            user.h_role_idx = h_role_idx
            user.h_user_updt_id = updt_id
        await commit_or_409(self.db, INVALID_REQUEST)
        return {"changed": len(targets), "moved": moved}

    # 직원들을 그룹에서 뺀다. 이 그룹이 아닌 사람은 그대로 둔다
    async def remove_users(self, h_role_idx: int, user_ids: list[int], me_idx: int, updt_id: str) -> dict:
        role = await self._find(h_role_idx)
        targets = [u for u in await self._targets(user_ids, me_idx) if u.h_role_idx == h_role_idx]
        for user in targets:
            self._log("USER_REMOVE", updt_id, h_role_idx, role.h_role_nm, target=user,
                      before=role.h_role_nm, after=NO_ROLE)
            user.h_role_idx = None
            user.h_user_updt_id = updt_id
        await commit_or_409(self.db, INVALID_REQUEST)
        return {"changed": len(targets)}


def get_role_service(db: AsyncSession = Depends(get_db)) -> RoleService:
    return RoleService(db)
