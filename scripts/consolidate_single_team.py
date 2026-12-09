"""
Script to consolidate teams to exactly ONE 'Fullstack Engineering Team'
and delete all other crews, duplicate test crews, and their associated data.
"""
import sqlite3
import shutil
import glob
import os

DB_PATH = "memory.db"
TARGET_CREW_ID = "crew_default"
TARGET_CREW_NAME = "Fullstack Engineering Team"

def main():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    print("=== 1. CHECK EXISTING CREWS ===")
    cur.execute("SELECT id, name, created_at FROM crews")
    all_crews = cur.fetchall()
    print(f"Total crews found: {len(all_crews)}")
    for cid, cname, cat in all_crews:
        print(f"  {cid:25} | {cname:35} | {cat}")

    # 2. Find any Google OAuth goal to preserve into crew_default
    cur.execute("SELECT id, crew_id, title, raw_prompt, status, progress_percentage FROM crew_goals WHERE title LIKE '%Google OAuth%' LIMIT 1")
    oauth_goal = cur.fetchone()
    if oauth_goal:
        gid, old_cid, title, prompt, status, prog = oauth_goal
        print(f"\nFound Google OAuth goal: {gid} in {old_cid}")
        # Check if already in crew_default
        cur.execute("SELECT id FROM crew_goals WHERE crew_id = ? AND title = ?", (TARGET_CREW_ID, title))
        existing_g = cur.fetchone()
        if not existing_g:
            print(f"  Migrating {gid} ({title}) to {TARGET_CREW_ID}...")
            cur.execute("UPDATE crew_goals SET crew_id = ? WHERE id = ?", (TARGET_CREW_ID, gid))
            cur.execute("UPDATE kanban_tasks SET crew_id = ? WHERE goal_id = ?", (TARGET_CREW_ID, gid))
        else:
            print(f"  Google OAuth goal already exists in {TARGET_CREW_ID}: {existing_g[0]}")

    # 3. Update target crew (crew_default)
    cur.execute("""
        UPDATE crews SET
            name = ?,
            domain_type = 'SOFTWARE_ENGINEERING',
            description = 'Đội ngũ phát triển phần mềm Fullstack, kiến trúc hệ thống, lập trình tính năng, sinh mã nguồn và thẩm định bảo mật.'
        WHERE id = ?
    """, (TARGET_CREW_NAME, TARGET_CREW_ID))
    print(f"\nUpdated {TARGET_CREW_ID} name to '{TARGET_CREW_NAME}'.")

    # 4. Ensure members in crew_default
    members_to_ensure = [
        ("lead_pm", "CHIEF_OF_STAFF", 0),
        ("tech_lead", "SPECIALIST", 1),
        ("senior_developer", "SPECIALIST", 2),
        ("qa_security_reviewer", "SPECIALIST", 3)
    ]
    for emp_id, role, priority in members_to_ensure:
        cur.execute("SELECT id FROM crew_members WHERE crew_id = ? AND employee_id = ?", (TARGET_CREW_ID, emp_id))
        if not cur.fetchone():
            import uuid
            mid = f"cm_{uuid.uuid4().hex[:8]}"
            cur.execute("""
                INSERT INTO crew_members (id, crew_id, employee_id, role_in_crew, priority_order, created_at)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (mid, TARGET_CREW_ID, emp_id, role, priority))
            print(f"  Added member {emp_id} to {TARGET_CREW_ID}")

    # 5. Get list of crew IDs to delete (ALL except TARGET_CREW_ID)
    cur.execute("SELECT id FROM crews WHERE id != ?", (TARGET_CREW_ID,))
    crews_to_delete = [r[0] for r in cur.fetchall()]
    print(f"\n=== 2. DELETING {len(crews_to_delete)} OTHER CREWS ===")

    for cid in crews_to_delete:
        print(f"Deleting data for crew {cid}...")
        cur.execute("DELETE FROM crew_members WHERE crew_id = ?", (cid,))
        cur.execute("DELETE FROM kanban_tasks WHERE crew_id = ?", (cid,))
        cur.execute("DELETE FROM crew_goals WHERE crew_id = ?", (cid,))
        cur.execute("DELETE FROM team_messages WHERE crew_id = ?", (cid,))
        cur.execute("DELETE FROM action_approvals WHERE crew_id = ?", (cid,))
        cur.execute("DELETE FROM workflow_node_results WHERE crew_id = ?", (cid,))
        cur.execute("DELETE FROM workflows WHERE crew_id = ?", (cid,))
        cur.execute("DELETE FROM crews WHERE id = ?", (cid,))

    conn.commit()

    # 6. Verify single remaining crew
    cur.execute("SELECT id, name, domain_type FROM crews")
    remaining = cur.fetchall()
    print(f"\n=== 3. VERIFICATION: REMAINING CREWS ({len(remaining)}) ===")
    for r in remaining:
        print(f"  ID: {r[0]} | Name: {r[1]} | Domain: {r[2]}")
        cur.execute("SELECT id, title, progress_percentage FROM crew_goals WHERE crew_id = ?", (r[0],))
        goals = cur.fetchall()
        print(f"  Goals ({len(goals)}):")
        for g in goals:
            print(f"    - [{g[2]}%] {g[0]}: {g[1]}")
        cur.execute("SELECT employee_id, role_in_crew FROM crew_members WHERE crew_id = ?", (r[0],))
        mems = cur.fetchall()
        print(f"  Members ({len(mems)}):")
        for m in mems:
            print(f"    - {m[0]} ({m[1]})")

    conn.close()

    # 7. Clean up disk test workspaces
    print("\n=== 4. CLEANING UP DISK WORKSPACES ===")
    for pattern in ["workspaces/test_crew_*", "workspaces/crew_test_*", "workspaces/proj_*", "workspaces/crew_1", "workspaces/crew_iso_*", "workspaces/crew_peer_*"]:
        for p in glob.glob(pattern):
            try:
                shutil.rmtree(p)
                print(f"  Removed directory: {p}")
            except Exception as e:
                print(f"  Failed to remove {p}: {e}")

    print("\nSUCCESS: All excess teams deleted. Exactly 1 'Fullstack Engineering Team' remains.")

if __name__ == "__main__":
    main()
