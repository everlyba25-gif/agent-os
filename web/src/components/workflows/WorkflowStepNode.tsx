'use client';

import React, { memo } from 'react';
import { Handle, Position, NodeProps, Node } from '@xyflow/react';
import { Bot, UserCheck, Trash2, FileText, ArrowRight, ShieldAlert } from 'lucide-react';

export interface WorkflowNodeData extends Record<string, unknown> {
  id: string;
  title: string;
  stepIndex: number;
  assigneeId: string;
  assigneeName: string;
  assigneeAvatar: string;
  isHuman: boolean;
  directive: string;
  inputArtifact?: string;
  inputArtifacts?: any[];
  outputArtifact?: string;
  outputArtifactType?: 'file' | 'dir';
  nodeType?: 'WORKER' | 'REVIEWER';
  reviewTargetNode?: string;
  maxRetryLoops?: number;
  requiresApproval?: boolean | number;
  executionMode?: 'SEQUENTIAL' | 'PARALLEL';
  parallelAssignees?: string[];
  joinStrategy?: 'BARRIER_JOIN' | 'FIRST_COMPLETE';
  onDeleteNode?: (nodeId: string) => void;
}

export type WorkflowNodeType = Node<WorkflowNodeData, 'workflowStep'>;

function WorkflowStepNodeComponent({ data, selected }: NodeProps<WorkflowNodeType>) {
  const nodeData = data;
  const isHuman = Boolean(nodeData.isHuman);
  const isParallel = nodeData.executionMode === 'PARALLEL';

  return (
    <div
      style={{
        width: '280px',
        background: '#ffffff',
        border: selected
          ? '2px solid #0969da'
          : isParallel
          ? '1.5px solid #0969da'
          : isHuman
          ? '1.5px solid rgba(99, 102, 241, 0.4)'
          : '1px solid #d0d7de',
        borderRadius: '12px',
        boxShadow: selected
          ? '0 0 0 3px rgba(9, 105, 218, 0.2), 0 10px 25px rgba(0, 0, 0, 0.1)'
          : isParallel
          ? '0 4px 16px rgba(9, 105, 218, 0.15)'
          : isHuman
          ? '0 4px 16px rgba(99, 102, 241, 0.08)'
          : '0 4px 14px rgba(0, 0, 0, 0.06)',
        transition: 'all 0.15s ease',
        cursor: 'pointer',
        overflow: 'hidden',
        position: 'relative'
      }}
    >
      {/* Left Input Handle (Target) */}
      <Handle
        type="target"
        position={Position.Left}
        title="📥 Đích nối (Target): Thả dây nối vào đây"
        style={{
          width: 14,
          height: 14,
          background: '#0969da',
          border: '2.5px solid #ffffff',
          boxShadow: '0 0 6px rgba(9, 105, 218, 0.5)',
          cursor: 'crosshair',
          left: -7,
          zIndex: 10
        }}
      />

      {/* Top Department / Role Accent Stripe */}
      <div
        style={{
          height: '3px',
          background: isParallel
            ? 'linear-gradient(90deg, #0969da 0%, #a855f7 100%)'
            : isHuman
            ? 'linear-gradient(90deg, #6366f1 0%, #a855f7 100%)'
            : 'linear-gradient(90deg, #0969da 0%, #0284c7 100%)'
        }}
      />

      <div style={{ padding: '12px 14px' }}>
        {/* Step Header */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', minWidth: 0 }}>
            <span style={{
              fontSize: '0.72rem',
              fontWeight: 700,
              padding: '1px 6px',
              borderRadius: '4px',
              background: 'rgba(0, 0, 0, 0.06)',
              color: '#57606a'
            }}>
              #{nodeData.stepIndex}
            </span>
            <span
              style={{
                fontWeight: 700,
                fontSize: '0.88rem',
                color: '#24292f',
                whiteSpace: 'nowrap',
                overflow: 'hidden',
                textOverflow: 'ellipsis'
              }}
              title={nodeData.title}
            >
              {nodeData.nodeType === 'REVIEWER' ? '🔍 ' : ''}{nodeData.title}
            </span>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
            {isParallel && (
              <span style={{
                fontSize: '0.65rem',
                fontWeight: 700,
                padding: '1px 6px',
                borderRadius: '4px',
                background: 'rgba(9, 105, 218, 0.1)',
                color: '#0969da',
                border: '1px solid rgba(9, 105, 218, 0.3)'
              }} title="Thực thi song song nhiều Agents">
                ⚡ SONG SONG
              </span>
            )}
            {nodeData.nodeType === 'REVIEWER' && (
              <span style={{
                fontSize: '0.65rem',
                fontWeight: 700,
                padding: '1px 5px',
                borderRadius: '4px',
                background: '#ffebe9',
                color: '#cf222e',
                border: '1px solid rgba(207, 34, 46, 0.2)'
              }}>
                Reviewer
              </span>
            )}
          </div>

          {nodeData.onDeleteNode && (
            <button
              onClick={e => {
                e.stopPropagation();
                nodeData.onDeleteNode?.(nodeData.id);
              }}
              style={{
                background: 'transparent',
                border: 'none',
                color: '#8b949e',
                cursor: 'pointer',
                padding: '2px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                borderRadius: '4px'
              }}
              title="Xóa bước này"
              onMouseEnter={e => (e.currentTarget.style.color = '#ef4444')}
              onMouseLeave={e => (e.currentTarget.style.color = '#8b949e')}
            >
              <Trash2 size={13} />
            </button>
          )}
        </div>

        {/* Assignee Card Info */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '6px 8px',
          background: isHuman ? 'rgba(99, 102, 241, 0.06)' : 'rgba(9, 105, 218, 0.04)',
          borderRadius: '8px',
          marginBottom: '8px',
          border: '1px solid rgba(0,0,0,0.04)'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', minWidth: 0 }}>
            <span style={{ fontSize: '1.1rem' }}>{nodeData.assigneeAvatar || (isHuman ? '👤' : '🤖')}</span>
            <span style={{
              fontSize: '0.78rem',
              fontWeight: 600,
              color: '#24292f',
              whiteSpace: 'nowrap',
              overflow: 'hidden',
              textOverflow: 'ellipsis'
            }}>
              {nodeData.assigneeName || 'Chưa phân công'}
            </span>
          </div>

          {isHuman ? (
            <span style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '3px',
              fontSize: '0.65rem',
              padding: '1px 6px',
              borderRadius: '10px',
              background: 'rgba(99, 102, 241, 0.15)',
              color: '#4f46e5',
              fontWeight: 700
            }}>
              <UserCheck size={10} /> Human
            </span>
          ) : (
            <span style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '3px',
              fontSize: '0.65rem',
              padding: '1px 6px',
              borderRadius: '10px',
              background: 'rgba(14, 165, 233, 0.15)',
              color: '#0284c7',
              fontWeight: 700
            }}>
              <Bot size={10} /> AI Agent
            </span>
          )}
        </div>

        {/* Directive Summary */}
        {nodeData.directive && (
          <div style={{
            fontSize: '0.75rem',
            color: '#57606a',
            lineHeight: '1.35',
            marginBottom: '8px',
            display: '-webkit-box',
            WebkitLineClamp: 2,
            WebkitBoxOrient: 'vertical',
            overflow: 'hidden',
            fontStyle: 'normal'
          }}>
            {nodeData.directive}
          </div>
        )}

        {/* Artifacts Tags */}
        {(nodeData.inputArtifact || (nodeData.inputArtifacts && nodeData.inputArtifacts.length > 0) || nodeData.outputArtifact) && (
          <div style={{
            display: 'flex',
            flexDirection: 'column',
            gap: '4px',
            paddingTop: '6px',
            borderTop: '1px solid #f0f2f5',
            fontSize: '0.72rem'
          }}>
            {nodeData.inputArtifacts && nodeData.inputArtifacts.length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '2px', color: '#57606a' }}>
                {nodeData.inputArtifacts.map((inp: any, idx: number) => {
                  const p = typeof inp === 'string' ? inp : inp.path;
                  const isDir = typeof inp === 'object' && inp.type === 'dir';
                  return (
                    <div key={idx} style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                      <span style={{ fontSize: '0.7rem' }}>{isDir ? '📁' : '📥'}</span>
                      <span style={{ fontWeight: 500, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                        {p}
                      </span>
                    </div>
                  );
                })}
              </div>
            ) : nodeData.inputArtifact ? (
              <div style={{ display: 'flex', alignItems: 'center', gap: '4px', color: '#57606a' }}>
                <span style={{ fontSize: '0.7rem' }}>📥</span>
                <span style={{ fontWeight: 500, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                  {nodeData.inputArtifact}
                </span>
              </div>
            ) : null}

            {nodeData.outputArtifact && (
              <div style={{ display: 'flex', alignItems: 'center', gap: '4px', color: '#0969da' }}>
                <span style={{ fontSize: '0.7rem' }}>{nodeData.outputArtifactType === 'dir' ? '📁' : '📤'}</span>
                <span style={{ fontWeight: 600, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                  {nodeData.outputArtifact}
                </span>
              </div>
            )}
          </div>
        )}

        {/* Human Approval Required Badge */}
        {Boolean(nodeData.requiresApproval) && (
          <div style={{
            marginTop: '6px',
            display: 'flex',
            alignItems: 'center',
            gap: '4px',
            fontSize: '0.68rem',
            color: '#d97706',
            background: 'rgba(245, 158, 11, 0.1)',
            padding: '2px 6px',
            borderRadius: '4px',
            fontWeight: 600
          }}>
            <ShieldAlert size={10} /> Cần Founder duyệt trước khi chuyển bước
          </div>
        )}
      </div>

      {/* Right Output Handle (Source) */}
      <Handle
        type="source"
        position={Position.Right}
        title="📤 Nguồn nối (Source): Kéo chuột từ đây sang bước khác"
        style={{
          width: 14,
          height: 14,
          background: '#0969da',
          border: '2.5px solid #ffffff',
          boxShadow: '0 0 6px rgba(9, 105, 218, 0.5)',
          cursor: 'crosshair',
          right: -7,
          zIndex: 10
        }}
      />
    </div>
  );
}

export const WorkflowStepNode = memo(WorkflowStepNodeComponent);
