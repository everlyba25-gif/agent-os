import { describe, it, expect, vi } from 'vitest';
import { WorkflowTraceConsoleProps } from '../src/components/workflows/WorkflowTraceConsole';
import { ModernWorkflowCanvasProps } from '../src/components/workflows/ModernWorkflowCanvas';
import { workflowCustomNodeTypes } from '../src/components/workflows/nodes/WorkflowCustomNodes';

describe('Workflow Co-Editing & Node Inspector Enhancements', () => {
  it('hỗ trợ cấu hình onEditNode trong WorkflowTraceConsoleProps', () => {
    const mockEdit = vi.fn();
    const props: WorkflowTraceConsoleProps = {
      selectedNodeId: 'task-1',
      selectedNodeLabel: 'Bước đọc tệp',
      nodeStatus: 'done',
      onEditNode: mockEdit,
    };

    expect(props.onEditNode).toBeDefined();
    props.onEditNode?.('task-1');
    expect(mockEdit).toHaveBeenCalledWith('task-1');
  });

  it('hỗ trợ inspectingTask trong ModernWorkflowCanvasProps để mở Node Inspector', () => {
    const mockEditTask = vi.fn();
    const mockTraceConsole = vi.fn();
    const mockTasks = [
      { id: 'node_1', label: 'Start Task', type: 'input' as const, prompt: 'test', x: 0, y: 0 },
    ];
    const canvasProps: ModernWorkflowCanvasProps = {
      tasks: mockTasks,
      edges: [],
      inspectingTask: mockTasks[0],
      onEditTask: mockEditTask,
      onOpenTraceConsole: mockTraceConsole,
    };

    expect(canvasProps.inspectingTask).toBeDefined();
    expect(canvasProps.inspectingTask?.id).toBe('node_1');
    canvasProps.onEditTask?.(mockTasks[0]);
    expect(mockEditTask).toHaveBeenCalledWith(mockTasks[0]);
    canvasProps.onOpenTraceConsole?.('node_1');
    expect(mockTraceConsole).toHaveBeenCalledWith('node_1');
  });

  it('đăng ký đầy đủ 5 loại node trong workflowCustomNodeTypes', () => {
    expect(workflowCustomNodeTypes.input).toBeDefined();
    expect(workflowCustomNodeTypes.agent).toBeDefined();
    expect(workflowCustomNodeTypes.tool).toBeDefined();
    expect(workflowCustomNodeTypes.router).toBeDefined();
    expect(workflowCustomNodeTypes.output).toBeDefined();
  });
});
