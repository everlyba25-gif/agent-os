# Kế hoạch Triển khai: Tinh giản Nút "Tạo mới" & Tính năng Đổi tên Đội ngũ & Mục tiêu

> **Dành cho Agentic Workers:** SUB-SKILL BẮT BUỘC: Sử dụng `superpowers:subagent-driven-development` (khuyên dùng) hoặc `superpowers:executing-plans` để thực thi kế hoạch này theo từng tác vụ. Các bước sử dụng cú pháp checkbox (`- [ ]`) để theo dõi tiến độ.

**Mục tiêu:** Loại bỏ các nút "Tạo mới" thừa trong dropdown Đội ngũ (giữ duy nhất 1 nút ngoài navbar), và xây dựng tính năng Đổi tên (Inline Rename) trực tiếp tại chỗ cho cả Đội ngũ (Crews) và Mục tiêu (Goals).

**Kiến trúc:** Bổ sung phương thức `update_crew` trong `crew_repo.py` và endpoint `PATCH /crews/{crew_id}` trong `crews_router.py`. Phía frontend (`web`), tích hợp inline edit input với sự kiện bàn phím `Enter` (lưu), `Esc` (hủy), `blur` (lưu) trên cả thanh điều khiển chính (Top HUD) và trong dropdown list của `TeamRoom.tsx` và `GoalSelector.tsx`.

**Tech Stack:** FastAPI (Python 3.9), SQLite, Next.js / React 19 (TypeScript), Lucide Icons.

## Ràng buộc Toàn cục (Global Constraints)
- Đảm bảo giữ đúng chuẩn ngôn ngữ tiếng Việt tự nhiên và giao diện tinh tế, sang trọng.
- Giữ duy nhất 1 nút `+ Tạo mới` (Đội ngũ) ở thanh trên cùng (bên ngoài), loại bỏ toàn bộ nút tạo mới bên trong dropdown menu.
- Trải nghiệm đổi tên phải là Inline Edit tại chỗ (biến text thành input, auto-focus, Enter/blur để lưu, Esc để hủy, ngăn chặn click propagation).
- Không phá vỡ dữ liệu SQLite hiện có.

---

### Task 1: Backend Crew Update API & Repository

**Files:**
- Modify: `src/repositories/crew_repo.py:75-95`
- Modify: `src/api/crews_router.py:55-70`
- Test: `tests/api/test_crew_rename_api.py`

**Interfaces:**
- Consumes: `crew_repo.get_crew(crew_id)`
- Produces: `crew_repo.update_crew(crew_id, name=None, description=None) -> Optional[Dict[str, Any]]`
- Endpoint: `PATCH /crews/{crew_id}` với payload `{"name": Optional[str], "description": Optional[str]}`

- [ ] **Step 1: Viết test cho API update crew và update goal**

Tạo file `tests/api/test_crew_rename_api.py`:
```python
import pytest
from fastapi.testclient import TestClient
from src.api.main import app
from src.database.db import get_db

@pytest.fixture
def client():
    return TestClient(app)

def test_rename_crew_api(client):
    db = get_db()
    # Tạo crew thử nghiệm
    crew = db.crew_repo.create_crew(
        name="Test Squad Initial",
        description="Initial desc",
        chief_of_staff_id="emp_projects_manager_01",
        linked_repo_path="/tmp/test_repo",
        workspace_dir="/tmp/test_ws"
    )
    crew_id = crew["id"]

    # Gọi PATCH để đổi tên
    res = client.patch(f"/api/v1/crews/{crew_id}", json={"name": "Test Squad Renamed"})
    assert res.status_code == 200
    data = res.json()
    assert data["name"] == "Test Squad Renamed"

    # Kiểm tra lại qua GET
    get_res = client.get(f"/api/v1/crews/{crew_id}")
    assert get_res.status_code == 200
    assert get_res.json()["name"] == "Test Squad Renamed"

def test_rename_goal_api(client):
    db = get_db()
    crew = db.crew_repo.create_crew(
        name="Goal Test Squad",
        description="Test desc",
        chief_of_staff_id="emp_projects_manager_01"
    )
    crew_id = crew["id"]

    goal = db.crew_goal_repo.create_goal(
        crew_id=crew_id,
        title="Initial Goal Title",
        raw_prompt="Implement initial goal"
    )
    goal_id = goal["id"]

    # Gọi PATCH đổi tên goal
    res = client.patch(f"/api/v1/crews/{crew_id}/goals/{goal_id}", json={"title": "Updated Goal Title"})
    assert res.status_code == 200
    data = res.json()
    assert data["title"] == "Updated Goal Title"
```

- [ ] **Step 2: Chạy test để xác nhận test thất bại (Red)**

Chạy: `./venv/bin/pytest tests/api/test_crew_rename_api.py -v`
Kỳ vọng: FAIL vì route `PATCH /api/v1/crews/{crew_id}` chưa tồn tại (405 Method Not Allowed hoặc 404).

- [ ] **Step 3: Triển khai update_crew trong repository và router**

Trong `src/repositories/crew_repo.py`, thêm method:
```python
    def update_crew(
        self,
        crew_id: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
        status: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            updates = []
            params = []
            if name is not None:
                updates.append("name = ?")
                params.append(name.strip())
            if description is not None:
                updates.append("description = ?")
                params.append(description.strip())
            if status is not None:
                updates.append("status = ?")
                params.append(status)
            if not updates:
                return self.get_crew(crew_id, conn=conn)

            params.append(crew_id)
            cursor.execute(f"UPDATE crews SET {', '.join(updates)} WHERE id = ?", tuple(params))
            if not self._is_raw_conn():
                conn.commit()
            return self.get_crew(crew_id, conn=conn)
        finally:
            if not self._is_raw_conn():
                conn.close()
```

Trong `src/api/crews_router.py`, thêm endpoint:
```python
@crews_router.patch("/{crew_id}")
async def update_crew_api(crew_id: str, payload: Dict[str, Any] = Body(...)):
    """Updates crew details such as name and description."""
    repo = _get_db().crew_repo
    name = payload.get("name")
    description = payload.get("description")
    status = payload.get("status")
    updated = repo.update_crew(crew_id, name=name, description=description, status=status)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Crew '{crew_id}' not found")
    return updated
```

- [ ] **Step 4: Chạy test để xác nhận test thành công (Green)**

Chạy: `./venv/bin/pytest tests/api/test_crew_rename_api.py -v`
Kỳ vọng: PASS cả 2 tests.

- [ ] **Step 5: Commit thay đổi Backend**

```bash
git add src/repositories/crew_repo.py src/api/crews_router.py tests/api/test_crew_rename_api.py
git commit -m "feat(api): add PATCH /crews/{crew_id} endpoint and update_crew repo method"
```

---

### Task 2: Frontend - Tinh giản Nút "Tạo mới" Đội ngũ

**Files:**
- Modify: `web/src/components/crews/TeamRoom.tsx:500-568`

**Interfaces:**
- Đảm bảo `TeamRoom.tsx` chỉ giữ 1 nút `+ Tạo mới` trên thanh HUD bar.
- Loại bỏ hoàn toàn nút header trong dropdown menu và item `+ + Tạo mới...` ở cuối danh sách.

- [ ] **Step 1: Xóa nút "+ Tạo mới" trong dropdown header của TeamRoom.tsx**
Xóa nút tại lines 501-516:
```tsx
// Xóa khối button onClick={() => setIsCreateCrewOpen(true)} ở header
```
Chỉ giữ lại tiêu đề:
```tsx
<div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '8px 10px' }}>
  <span style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-secondary)', textTransform: 'uppercase' }}>
    Các Nhóm Tự Trị ({crews.length})
  </span>
</div>
```

- [ ] **Step 2: Xóa mục "+ + Tạo mới..." ở footer của dropdown menu**
Xóa khối borderTop và button ở lines 548-565 trong `TeamRoom.tsx`.

- [ ] **Step 3: Kiểm tra biên dịch TypeScript**
Chạy: `cd web && npx tsc --noEmit`
Kỳ vọng: 0 lỗi.

- [ ] **Step 4: Commit thay đổi tinh giản nút**
```bash
git add web/src/components/crews/TeamRoom.tsx
git commit -m "fix(ui): remove redundant create buttons from crew dropdown, keep single HUD button"
```

---

### Task 3: Frontend - Tính năng Inline Rename Đội ngũ (Crew)

**Files:**
- Modify: `web/src/components/crews/TeamRoom.tsx`

**Interfaces:**
- State: `editingCrewId: string | null`, `editingCrewName: string`
- Method: `handleRenameCrew(crewId: string, newName: string)` gọi `PATCH /api/v1/crews/{crewId}`
- UI Elements:
  - Icon bút chì ✏️ (`Pencil` / `Edit2`) trên Top HUD bar cạnh tên đội ngũ đang chọn.
  - Icon bút chì ✏️ trên từng item trong dropdown menu khi hover.
  - Input field xuất hiện thay thế text khi `editingCrewId === crew.id`.
  - Phím `Enter` / sự kiện `onBlur` lưu thay đổi; phím `Escape` hủy sửa.

- [ ] **Step 1: Bổ sung icon Edit2 từ lucide-react và thêm state inline rename**
Trong `TeamRoom.tsx`:
```tsx
import { ..., Edit2, Check, X } from 'lucide-react';

const [editingCrewId, setEditingCrewId] = useState<string | null>(null);
const [editingCrewName, setEditingCrewName] = useState<string>('');
```

- [ ] **Step 2: Triển khai hàm handleRenameCrew**
```tsx
const handleRenameCrew = async (crewId: string, newName: string) => {
  const trimmed = newName.trim();
  setEditingCrewId(null);
  if (!trimmed || trimmed === activeCrew?.name) return;

  try {
    const res = await fetch(getApiUrl(`/api/v1/crews/${crewId}`), {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: trimmed })
    });
    if (res.ok) {
      const updated = await res.json();
      setCrews(prev => prev.map(c => c.id === crewId ? { ...c, name: updated.name } : c));
    }
  } catch (err) {
    console.error('Failed to rename crew:', err);
  }
};
```

- [ ] **Step 3: Tích hợp Inline Edit trên Top HUD bar**
Khi `editingCrewId === activeCrew?.id`:
Hiển thị ô `<input>` với viền highlight, tự động `autoFocus`, `onKeyDown` xử lý `Enter` và `Escape`, `onBlur` tự lưu, `onClick={e => e.stopPropagation()}`.
Khi không chỉnh sửa:
Hiển thị tên đội ngũ kèm icon `Edit2` nhỏ hiển thị khi hover hoặc luôn có màu dịu nhẹ, bấm vào kích hoạt `setEditingCrewId(activeCrew.id)` và `setEditingCrewName(activeCrew.name)`.

- [ ] **Step 4: Tích hợp Inline Edit trong danh sách Dropdown**
Trong `crews.map(c => ...)`:
Hiển thị icon `Edit2` ở bên phải mỗi hàng (trước hoặc cạnh icon check active). Khi click vào icon bút chì:
`e.stopPropagation()` để không làm switch crew ngay lập tức, bật chế độ inline edit cho crew đó.

- [ ] **Step 5: Kiểm tra biên dịch TypeScript**
Chạy: `cd web && npx tsc --noEmit`
Kỳ vọng: 0 lỗi.

- [ ] **Step 6: Commit tính năng đổi tên Crew**
```bash
git add web/src/components/crews/TeamRoom.tsx
git commit -m "feat(ui): add inline rename functionality for crews on HUD bar and dropdown"
```

---

### Task 4: Frontend - Tính năng Inline Rename Mục tiêu (Goal)

**Files:**
- Modify: `web/src/components/crews/GoalSelector.tsx`

**Interfaces:**
- State: `editingGoalId: string | null`, `editingGoalTitle: string`
- Callback / Update: `handleRenameGoal(goalId: string, newTitle: string)` gọi `PATCH /api/v1/crews/{crewId}/goals/{goalId}`
- UI Elements:
  - Icon bút chì ✏️ trên Pill Trigger của Mục tiêu.
  - Icon bút chì ✏️ trên từng mục tiêu trong dropdown list.
  - Phím `Enter` / `onBlur` lưu tên mục tiêu mới; phím `Escape` hủy.

- [ ] **Step 1: Bổ sung icon Edit2 và state inline rename trong GoalSelector.tsx**
```tsx
import { ..., Edit2 } from 'lucide-react';

const [editingGoalId, setEditingGoalId] = useState<string | null>(null);
const [editingGoalTitle, setEditingGoalTitle] = useState<string>('');
```

- [ ] **Step 2: Triển khai hàm handleRenameGoal**
```tsx
const handleRenameGoal = async (goalId: string, newTitle: string) => {
  const trimmed = newTitle.trim();
  setEditingGoalId(null);
  if (!trimmed || trimmed === activeGoal?.title) return;

  try {
    const res = await fetch(getApiUrl(`/api/v1/crews/${crewId}/goals/${goalId}`), {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title: trimmed })
    });
    if (res.ok) {
      const updated = await res.json();
      // Cập nhật mục tiêu trong danh sách goals (thông qua cập nhật prop hoặc state)
      if (onGoalCreated) {
        // Cập nhật hoặc trigger refresh
      }
      activeGoal.title = updated.title;
    }
  } catch (err) {
    console.error('Failed to rename goal:', err);
  }
};
```

- [ ] **Step 3: Tích hợp Inline Edit trên Goal Pill Trigger**
Khi click bút chì cạnh `activeGoal.title`: chuyển thành ô `input` inline. Enter hoặc blur gọi `handleRenameGoal(activeGoal.id, editingGoalTitle)`.

- [ ] **Step 4: Tích hợp Inline Edit trong danh sách Dropdown Mục tiêu**
Mỗi hàng mục tiêu khi hover hiển thị icon bút chì. Click vào bật inline edit cho mục tiêu đó.

- [ ] **Step 5: Kiểm tra biên dịch TypeScript**
Chạy: `cd web && npx tsc --noEmit`
Kỳ vọng: 0 lỗi.

- [ ] **Step 6: Commit tính năng đổi tên Mục tiêu**
```bash
git add web/src/components/crews/GoalSelector.tsx
git commit -m "feat(ui): add inline rename functionality for executive goals"
```

---

### Task 5: Kiểm thử Tổng thể & Cập nhật Hệ thống

**Files:**
- Submodule `web` & root git repository.

- [ ] **Step 1: Chạy toàn bộ test backend**
Chạy: `./venv/bin/pytest tests/api/test_crew_rename_api.py -v`
Kỳ vọng: PASS 100%.

- [ ] **Step 2: Kiểm tra biên dịch frontend**
Chạy: `cd web && npx tsc --noEmit`
Kỳ vọng: 0 lỗi.

- [ ] **Step 3: Kiểm tra trạng thái máy chủ**
Chạy: `curl -sI http://localhost:5020`
Kỳ vọng: HTTP/1.1 200 OK.

- [ ] **Step 4: Commit và đồng bộ root submodule**
```bash
git add web
git commit -m "chore: update web submodule with single create button and inline renaming for crews and goals"
```
