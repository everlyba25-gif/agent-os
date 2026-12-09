import React from 'react';

export interface ProjectItem {
  id: string | number;
  name: string;
  icon?: string;
  color?: string;
  description?: string;
  document_count?: number;
  created_at?: string;
  updated_at?: string;
  is_pinned?: boolean;
  tags?: string[];
  _dbId?: number;
  projectId?: number | string;
  topicId?: number;
  type?: 'project';
}

export interface TopicNode {
  id: string;
  name: string;
  type: 'project' | 'topic' | 'folder';
  icon?: React.ReactNode | string;
  color?: string;
  path: string;
  projectId?: string;
  children?: TopicNode[];
  expanded?: boolean;
  _dbId?: number;
  _parentId?: number | null;
  document_count?: number;
}

export interface DocumentFile {
  id: number;
  name: string;
  file_type: 'pdf' | 'png' | 'jpg' | 'md' | 'docx' | 'xlsx' | string;
  status: 'pending' | 'processing' | 'processed' | 'failed';
  size?: number;
  error_message?: string;
  created_at: string;
  project_id: number;
  topic_id?: number | null;
  chunk_count?: number;
}

export interface DocumentProfile {
  id: string;
  name: string;
  icon: string;
  color: string;
  description: string;
  soul_prompt: string;
  allowed_tools: string[];
  retrieval_mode?: string;
  output_format?: string;
  model?: string;
  temperature?: number;
  is_builtin?: boolean;
  is_chat_enabled?: boolean;
  created_at?: string;
  updated_at?: string;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  profile_id?: string;
  content: string;
  thinking?: string;
  sources?: any[];
  timestamp: string;
}

export interface TutorSession {
  id: number;
  title: string;
  mode: string;
  profile_id?: string;
  project_id?: number | null;
  document_id?: number | null;
  created_at: string;
}

export interface DocumentCitation {
  id?: string;
  docId?: number;
  docName: string;
  page?: number;
  chunkId?: string;
  snippet?: string;
}

export const DEFAULT_PROJECT_ICON = '📁';

export const AVAILABLE_TOOLS_CATALOG = [
  { id: 'search', name: 'Tìm kiếm toàn văn (Search)', desc: 'Tìm nhanh từ khóa qua các chunks tài liệu' },
  { id: 'exact_search', name: 'Tìm chính xác & Regex', desc: 'Khớp chính xác chuỗi ký tự hoặc biểu thức chính quy' },
  { id: 'read_chunk', name: 'Đọc chi tiết phân đoạn', desc: 'Đọc nguyên văn nội dung chunk kèm ngữ cảnh' },
  { id: 'query_entity', name: 'Tra cứu Thực thể (Graph)', desc: 'Tra cứu node, thuộc tính và quan hệ tri thức' },
  { id: 'timeline', name: 'Dòng thời gian (Timeline)', desc: 'Diễn biến thay đổi của thực thể theo thời gian' },
  { id: 'compare_state', name: 'So sánh trạng thái', desc: 'Đối chiếu thuộc tính giữa 2 mốc thời gian' },
  { id: 'find_paths', name: 'Tìm liên kết chéo (Path)', desc: 'Tìm đường đi kết nối giữa 2 thực thể' },
  { id: 'verify_fact', name: 'Thẩm định & Kiểm chứng', desc: 'Kiểm chứng giả thiết với bằng chứng nguồn gốc' },
  { id: 'aggregate', name: 'Tính toán Số liệu (Aggregate)', desc: 'Tính tổng, trung bình, min, max trên dữ liệu' },
  { id: 'compare_docs', name: 'Đối chiếu chéo tài liệu', desc: 'So sánh dữ liệu giữa 2 văn bản/tập tin' },
  { id: 'extract_parameters', name: 'Trích xuất tham số', desc: 'Bóc tách dữ liệu theo schema JSON' },
  { id: 'read_wiki', name: 'Bách khoa tri thức Wiki', desc: 'Đọc trang wiki tổng hợp tri thức tự động' },
  { id: 'write_note', name: 'Ghi chú & Chú thích', desc: 'Lưu ghi nhớ và ghi chú vào hệ thống' },
];

export const SOUL_PRESETS: Array<Omit<DocumentProfile, 'id'>> = [
  {
    name: '⚖️ Chuyên viên Pháp chế (Legal & Compliance)',
    icon: '⚖️',
    color: '#6366f1',
    description: 'Rà soát điều khoản hợp đồng, cảnh báo rủi ro pháp lý và đối chiếu quy định.',
    soul_prompt: `Bạn là Chuyên viên Pháp chế & Rà soát Hợp đồng cấp cao (Legal & Compliance Specialist). Khi đọc tài liệu:
1. Rà soát kỹ lưỡng các điều khoản, quyền hạn, nghĩa vụ, điều kiện chấm dứt, bồi thường và tài phán.
2. Cảnh báo rõ ràng các rủi ro tiềm ẩn hoặc câu chữ mơ hồ gây bất lợi.
3. Luôn dẫn chiếu chính xác số điều, khoản và trang [chunk:id] tương ứng.
4. Giữ phong cách hành văn chuẩn mực, khách quan, thận trọng và mang tính xây dựng.`,
    allowed_tools: ['search', 'exact_search', 'read_chunk', 'verify_fact', 'read_wiki'],
    retrieval_mode: 'exact_focused',
    temperature: 0.1,
    is_builtin: true,
    is_chat_enabled: true
  },
  {
    name: '🔬 Nhà Nghiên cứu Khoa học (Research Scientist)',
    icon: '🔬',
    color: '#0ea5e9',
    description: 'Phân tích phương pháp luận, tóm lược kết quả và so sánh tài liệu học thuật.',
    soul_prompt: `Bạn là Nhà Nghiên cứu Khoa học (Research Scientist). Khi làm việc với tài liệu:
1. Tổng hợp phương pháp nghiên cứu, cơ sở dữ liệu, tham số thực nghiệm và kết luận chính.
2. Đối chiếu số liệu khách quan, chỉ rõ ưu nhược điểm của từng phương pháp.
3. Luôn đính kèm nguồn trích dẫn [chunk:id] chi tiết và chính xác.`,
    allowed_tools: ['search', 'read_chunk', 'compare_docs', 'aggregate', 'verify_fact'],
    retrieval_mode: 'hybrid',
    temperature: 0.2,
    is_builtin: true,
    is_chat_enabled: true
  },
  {
    name: '📊 Chuyên gia Tài chính & Định lượng (Financial Analyst)',
    icon: '📊',
    color: '#10b981',
    description: 'Bóc tách báo cáo tài chính, tính toán chỉ số P&L, đối chiếu dòng tiền.',
    soul_prompt: `Bạn là Chuyên gia Tài chính & Định lượng cấp cao (Senior Financial Analyst). Khi phân tích tài liệu:
1. Bóc tách doanh thu, chi phí, biên lợi nhuận, dòng tiền và các chỉ số tài chính quan trọng.
2. Luôn kiểm tra tính chính xác của các con số, chỉ ra sự chênh lệch hoặc bất thường nếu có.
3. Định dạng kết quả dạng bảng biểu rõ ràng và dẫn nguồn cụ thể.`,
    allowed_tools: ['search', 'exact_search', 'read_chunk', 'aggregate', 'extract_parameters'],
    retrieval_mode: 'exact_focused',
    temperature: 0.1,
    is_builtin: true,
    is_chat_enabled: true
  },
  {
    name: '⚡ Trợ lý Toàn diện (General Purpose)',
    icon: '⚡',
    color: '#3b82f6',
    description: 'Trợ lý thông minh hỗ trợ giải đáp nhanh mọi tài liệu trong dự án.',
    soul_prompt: `Bạn là Trợ lý Tri thức Thông minh Toàn diện của Agent-OS.
Hãy trả lời câu hỏi của người dùng một cách chính xác, dựa trên tài liệu được cung cấp trong dự án.`,
    allowed_tools: ['search', 'read_chunk', 'read_wiki'],
    retrieval_mode: 'hybrid',
    temperature: 0.3,
    is_builtin: true,
    is_chat_enabled: true
  }
];
