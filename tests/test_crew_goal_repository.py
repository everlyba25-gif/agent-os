import sqlite3
import pytest
from src.database.migrations.schema import init_all_tables
from src.repositories.crew_goal_repo import CrewGoalRepository

def test_crew_goal_repository_crud():
    conn = sqlite3.connect(":memory:")
    init_all_tables(conn)
    cursor = conn.cursor()
    
    # Insert crew for foreign key
    cursor.execute("INSERT INTO crews (id, name, chief_of_staff_id, workspace_dir) VALUES ('c1', 'Squad 1', 'cos1', '/tmp/squad1')")
    conn.commit()
    
    repo = CrewGoalRepository(conn)
    goal = repo.create_goal(
        crew_id='c1', 
        title='VietQR Integration', 
        raw_prompt='Build QR feature', 
        metadata={'priority': 'high'}
    )
    assert goal['id'].startswith('goal_')
    assert goal['title'] == 'VietQR Integration'
    assert goal['status'] == 'in_progress'
    assert goal['metadata']['priority'] == 'high'
    
    # List goals
    goals = repo.list_goals_for_crew('c1')
    assert len(goals) == 1
    assert goals[0]['id'] == goal['id']
    
    # Update status
    repo.update_goal_status(goal['id'], 'completed', progress_percentage=100)
    fetched = repo.get_goal(goal['id'])
    assert fetched['status'] == 'completed'
    assert fetched['progress_percentage'] == 100
    assert fetched['completed_at'] is not None

    # Update title and raw_prompt
    repo.update_goal(goal['id'], title='VietQR Integration v2', raw_prompt='Updated prompt detail')
    fetched = repo.get_goal(goal['id'])
    assert fetched['title'] == 'VietQR Integration v2'
    assert fetched['raw_prompt'] == 'Updated prompt detail'

    # Test active goal retrieval and auto-creation
    # Since existing goal is completed, get_active_goal should create or return default
    active = repo.get_active_goal('c1', auto_create=True)
    assert active is not None
    assert active['status'] == 'in_progress'

    conn.close()
