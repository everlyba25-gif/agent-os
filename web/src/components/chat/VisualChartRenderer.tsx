import React, { useState, useEffect, useRef, useId } from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  LineChart,
  Line,
  AreaChart,
  Area,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import { Code, Eye, Copy, Check, AlertCircle, ZoomIn, ZoomOut, RotateCcw, Maximize2, Minimize2 } from 'lucide-react';

const CHART_COLORS = [
  '#0969da', // Blue
  '#2da44e', // Green
  '#bf8700', // Yellow
  '#cf222e', // Red
  '#8250df', // Purple
  '#1b7c83', // Teal
  '#fa4549', // Coral
  '#d4a72c', // Gold
];

interface ChartSeriesConfig {
  key: string;
  name?: string;
  color?: string;
}

interface ChartConfig {
  type?: 'bar' | 'line' | 'area' | 'pie';
  title?: string;
  xAxisKey?: string;
  dataKey?: string; // For Pie charts
  data?: any[];
  series?: ChartSeriesConfig[];
}

interface VisualChartRendererProps {
  language: string;
  code: string;
}

function parsePseudoMermaidChart(code: string): ChartConfig | null {
  const lines = code.split('\n').map(l => l.trim()).filter(Boolean);
  if (lines.length === 0) return null;
  const firstLine = lines[0].toLowerCase();
  
  const isPseudoChart = (
    firstLine.includes('bar chart') || 
    firstLine.includes('barchart') || 
    firstLine.includes('pie chart') || 
    firstLine.includes('piechart') || 
    firstLine.includes('line chart') || 
    firstLine.includes('xychart') ||
    lines.some(l => l.toLowerCase().startsWith('xaxis') || l.toLowerCase().startsWith('yaxis'))
  );

  if (!isPseudoChart) return null;

  let type: 'bar' | 'line' | 'pie' = 'bar';
  if (firstLine.includes('pie')) type = 'pie';
  else if (firstLine.includes('line')) type = 'line';

  let title = '';
  let xAxisLabel = 'Danh mục';
  let yAxisLabel = 'Giá trị';
  const data: any[] = [];

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const lower = line.toLowerCase();
    if (lower.startsWith('title ')) {
      title = line.substring(6).trim();
      continue;
    }
    if (lower.startsWith('xaxis ')) {
      xAxisLabel = line.substring(6).trim();
      continue;
    }
    if (lower.startsWith('yaxis ')) {
      yAxisLabel = line.substring(6).trim();
      continue;
    }

    // Match "key" : value or key : value or "key" value
    const kvMatch = line.match(/^["']?([^"':\t]+)["']?\s*[:\t]\s*([0-9.,]+)/);
    if (kvMatch) {
      const name = kvMatch[1].trim();
      const val = parseFloat(kvMatch[2].replace(/,/g, ''));
      if (!isNaN(val)) {
        data.push({ name, value: val });
      }
    }
  }

  if (data.length > 0) {
    return {
      type,
      title: title || 'Biểu đồ phân tích dữ liệu',
      xAxisKey: 'name',
      dataKey: 'value',
      data,
      series: [{ key: 'value', name: yAxisLabel || 'Giá trị', color: '#0969da' }]
    };
  }
  return null;
}

function VisualChartRendererComponent({ language, code }: VisualChartRendererProps) {
  const [viewMode, setViewMode] = useState<'visual' | 'code'>('visual');
  const [copied, setCopied] = useState(false);
  const [zoomLevel, setZoomLevel] = useState(1);
  const [isFullscreen, setIsFullscreen] = useState(false);

  // Mermaid states
  const [svgContent, setSvgContent] = useState<string>('');
  const [mermaidError, setMermaidError] = useState<string | null>(null);
  const [isRenderingMermaid, setIsRenderingMermaid] = useState(false);

  // Chart data states
  const [chartConfig, setChartConfig] = useState<ChartConfig | null>(null);
  const [chartError, setChartError] = useState<string | null>(null);

  const containerId = useId().replace(/[:]/g, '_');
  const cleanCode = (code || '').trim();

  // Close fullscreen on ESC key
  useEffect(() => {
    if (!isFullscreen) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setIsFullscreen(false);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isFullscreen]);

  // Copy handler
  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(cleanCode);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy chart code:', err);
    }
  };

  // Process Mermaid diagram & auto-convert pseudo chart
  useEffect(() => {
    if (language !== 'mermaid') return;

    // 1. Check if it is a pseudo bar/pie/line chart
    const pseudoConfig = parsePseudoMermaidChart(cleanCode);
    if (pseudoConfig) {
      setChartConfig(pseudoConfig);
      setChartError(null);
      setSvgContent('');
      setMermaidError(null);
      return;
    }

    let isMounted = true;
    setIsRenderingMermaid(true);
    setMermaidError(null);

    const renderMermaid = async () => {
      try {
        const mermaid = (await import('mermaid')).default;
        mermaid.initialize({
          startOnLoad: false,
          theme: 'default',
          securityLevel: 'loose',
          fontFamily: 'system-ui, -apple-system, sans-serif',
        });

        const uniqueId = `mermaid_${containerId}_${Math.floor(Math.random() * 10000)}`;
        const { svg } = await mermaid.render(uniqueId, cleanCode);
        if (isMounted) {
          setSvgContent(svg);
          setIsRenderingMermaid(false);
        }
      } catch (err: any) {
        if (isMounted) {
          console.error('Mermaid render error:', err);
          const fallbackConfig = parsePseudoMermaidChart(cleanCode);
          if (fallbackConfig) {
            setChartConfig(fallbackConfig);
            setChartError(null);
            setSvgContent('');
            setMermaidError(null);
          } else {
            setMermaidError(err?.message || 'Không thể render biểu đồ Mermaid');
          }
          setIsRenderingMermaid(false);
        }
      }
    };

    renderMermaid();

    return () => {
      isMounted = false;
    };
  }, [language, cleanCode, containerId]);

function safeParseChartJson(rawCode: string): any {
  if (!rawCode || !rawCode.trim()) return null;

  // 1. Remove markdown fences & leading/trailing identifiers
  let s = rawCode.trim();
  s = s.replace(/^```[a-zA-Z0-9_\-:]*\s*/i, '');
  s = s.replace(/```\s*$/i, '');
  s = s.trim();

  // Try direct parse first
  try {
    return JSON.parse(s);
  } catch (_) {}

  // 2. Strip single-line & multi-line comments
  s = s.replace(/\/\/.*$/gm, '');
  s = s.replace(/\/\*[\s\S]*?\*\//g, '');

  // 3. Remove trailing commas in objects and arrays: , } -> } and , ] -> ]
  s = s.replace(/,\s*([}\]])/g, '$1');

  // 4. Fix unquoted keys (e.g. { name: "A", value: 10 })
  s = s.replace(/([{,]\s*)([a-zA-Z0-9_]+)\s*:/g, '$1"$2":');

  // 5. Replace single quotes around strings: 'value' -> "value"
  s = s.replace(/'([^'\\]*(?:\\.[^'\\]*)*)'/g, '"$1"');

  // 6. Remove trailing commas again
  s = s.replace(/,\s*([}\]])/g, '$1');

  try {
    return JSON.parse(s);
  } catch (_) {}

  // 7. If streaming / truncated JSON (missing closing braces/brackets)
  let openBraces = (s.match(/{/g) || []).length - (s.match(/}/g) || []).length;
  let openBrackets = (s.match(/\[/g) || []).length - (s.match(/\]/g) || []).length;
  
  if (openBraces > 0 || openBrackets > 0) {
    let repaired = s.replace(/,\s*$/, '');
    while (openBrackets > 0) {
      repaired += ']';
      openBrackets--;
    }
    while (openBraces > 0) {
      repaired += '}';
      openBraces--;
    }
    try {
      return JSON.parse(repaired);
    } catch (_) {}
  }

  // 8. Try matching any embedded JSON object {...} in the text
  const match = s.match(/\{[\s\S]*\}/);
  if (match) {
    try {
      const candidate = match[0].replace(/,\s*([}\]])/g, '$1');
      return JSON.parse(candidate);
    } catch (_) {}
  }

  return null;
}

  // Process JSON Chart (Recharts)
  useEffect(() => {
    if (language !== 'chart' && language !== 'json:chart' && language !== 'recharts') return;

    try {
      const parsed = safeParseChartJson(cleanCode);

      if (!parsed || typeof parsed !== 'object') {
        setChartError('Đang cập nhật hoặc định dạng biểu đồ JSON chưa hoàn tất.');
        return;
      }

      if (!Array.isArray(parsed.data) || parsed.data.length === 0) {
        setChartError('Biểu đồ chưa có dữ liệu mảng (data).');
        return;
      }

      setChartConfig({
        type: parsed.type || 'bar',
        title: parsed.title || '',
        xAxisKey: parsed.xAxisKey || Object.keys(parsed.data[0] || {})[0] || 'name',
        dataKey: parsed.dataKey || 'value',
        data: parsed.data,
        series: parsed.series || (
          Object.keys(parsed.data[0] || {})
            .filter(k => k !== (parsed.xAxisKey || 'name') && typeof parsed.data[0][k] === 'number')
            .map((k, idx) => ({
              key: k,
              name: k,
              color: CHART_COLORS[idx % CHART_COLORS.length]
            }))
        )
      });
      setChartError(null);
    } catch (err: any) {
      setChartError('Không thể phân tích dữ liệu biểu đồ JSON.');
    }
  }, [language, cleanCode]);

  const isMermaid = language === 'mermaid' && !chartConfig;
  const isDataChart = language === 'chart' || language === 'json:chart' || language === 'recharts' || !!chartConfig;

  if (!isMermaid && !isDataChart) {
    return null;
  }

  const chartElement = (
    <div style={{
      margin: isFullscreen ? 0 : '12px 0',
      borderRadius: '8px',
      border: '1px solid var(--border-color, #d0d7de)',
      background: 'var(--card-bg, #ffffff)',
      overflow: 'hidden',
      boxShadow: isFullscreen ? '0 12px 40px rgba(0,0,0,0.25)' : '0 2px 8px rgba(0,0,0,0.04)',
      width: isFullscreen ? '92vw' : '100%',
      maxWidth: isFullscreen ? '1200px' : '100%',
      height: isFullscreen ? '85vh' : 'auto',
      display: 'flex',
      flexDirection: 'column',
    }}>
      {/* Chart Toolbar (Sticky on top) */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '8px 14px',
        background: 'var(--panel-bg, #f6f8fa)',
        borderBottom: '1px solid var(--border-color, #d0d7de)',
        fontSize: '0.82rem',
        color: 'var(--text-secondary, #57606a)',
        flexShrink: 0,
        position: 'sticky',
        top: 0,
        zIndex: 10
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontWeight: 600 }}>
          <span style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '4px',
            color: 'var(--accent-color, #0969da)'
          }}>
            {isMermaid ? '📊 Sơ đồ Mermaid' : `📈 Biểu đồ ${chartConfig?.title ? `(${chartConfig.title})` : 'Trực quan'}`}
          </span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
          {/* 1. Zoom Out Button */}
          <button
            type="button"
            onClick={() => setZoomLevel(prev => Math.max(0.5, Math.round((prev - 0.2) * 10) / 10))}
            style={{
              background: '#ffffff',
              border: '1px solid var(--border-color, #d0d7de)',
              cursor: 'pointer',
              padding: '3px 6px',
              borderRadius: '4px',
              color: 'var(--text-secondary, #57606a)',
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center',
              height: '26px'
            }}
            title="Thu nhỏ (-)"
          >
            <ZoomOut size={13} />
          </button>

          {/* 2. 100% Reset Button */}
          <button
            type="button"
            onClick={() => setZoomLevel(1)}
            style={{
              background: '#ffffff',
              border: '1px solid var(--border-color, #d0d7de)',
              cursor: 'pointer',
              padding: '3px 8px',
              borderRadius: '4px',
              color: 'var(--text-secondary, #57606a)',
              fontSize: '0.75rem',
              fontWeight: 600,
              height: '26px',
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center'
            }}
            title="Đặt lại mức thu phóng (100%)"
          >
            {Math.round(zoomLevel * 100)}%
          </button>

          {/* 3. Zoom In Button */}
          <button
            type="button"
            onClick={() => setZoomLevel(prev => Math.min(3.0, Math.round((prev + 0.2) * 10) / 10))}
            style={{
              background: '#ffffff',
              border: '1px solid var(--border-color, #d0d7de)',
              cursor: 'pointer',
              padding: '3px 6px',
              borderRadius: '4px',
              color: 'var(--text-secondary, #57606a)',
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center',
              height: '26px'
            }}
            title="Phóng to (+)"
          >
            <ZoomIn size={13} />
          </button>

          {/* 4. Vertical Divider Separator */}
          <div style={{
            width: '1px',
            height: '18px',
            background: 'var(--border-color, #d0d7de)',
            margin: '0 3px'
          }} />

          {/* 5. Fullscreen Expand / Collapse Button */}
          <button
            type="button"
            onClick={() => setIsFullscreen(prev => !prev)}
            style={{
              background: isFullscreen ? 'rgba(9, 105, 218, 0.15)' : '#ffffff',
              border: `1px solid ${isFullscreen ? '#0969da' : 'var(--border-color, #d0d7de)'}`,
              color: isFullscreen ? '#0969da' : 'var(--text-primary, #24292f)',
              borderRadius: '4px',
              padding: '3px 7px',
              cursor: 'pointer',
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center',
              height: '26px'
            }}
            title={isFullscreen ? 'Thu nhỏ cửa sổ (Esc)' : 'Mở rộng toàn màn hình'}
            aria-label="Mở rộng toàn màn hình"
          >
            {isFullscreen ? (
              <Minimize2 size={13} strokeWidth={2} color="#0969da" />
            ) : (
              <Maximize2 size={13} strokeWidth={2} color="#24292f" />
            )}
          </button>

          {/* 6. Toggle View Mode (Icon only, NO label text) */}
          <button
            type="button"
            onClick={() => setViewMode(viewMode === 'visual' ? 'code' : 'visual')}
            style={{
              background: viewMode === 'code' ? 'rgba(9, 105, 218, 0.15)' : 'rgba(9, 105, 218, 0.06)',
              border: '1px solid var(--accent-color, #0969da)',
              color: 'var(--accent-color, #0969da)',
              borderRadius: '4px',
              padding: '3px 8px',
              cursor: 'pointer',
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center',
              height: '26px'
            }}
            title={viewMode === 'visual' ? 'Xem Code' : 'Xem Biểu đồ'}
          >
            {viewMode === 'visual' ? <Code size={14} /> : <Eye size={14} />}
          </button>
        </div>
      </div>

      {/* Main Content Render (Scrollable Canvas Container) */}
      <div style={{
        flex: 1,
        padding: '16px',
        background: '#ffffff',
        minHeight: '220px',
        maxHeight: isFullscreen ? 'calc(85vh - 60px)' : '480px',
        overflow: 'auto',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'stretch',
        position: 'relative'
      }}>
        {viewMode === 'code' ? (
          <pre style={{
            width: '100%',
            margin: 0,
            padding: '14px',
            background: 'var(--panel-bg, #f6f8fa)',
            borderRadius: '6px',
            fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace',
            fontSize: '0.85rem',
            overflow: 'auto',
            lineHeight: 1.5,
            border: '1px solid var(--border-color, #d0d7de)'
          }}>
            <code>{cleanCode}</code>
          </pre>
        ) : (
          <>
            {/* Mermaid Render Mode */}
            {isMermaid && (
              <>
                {isRenderingMermaid && (
                  <div style={{ color: 'var(--text-secondary)', fontSize: '0.88rem', padding: '32px 0', textAlign: 'center' }}>
                    Đang dựng sơ đồ Mermaid...
                  </div>
                )}

                {mermaidError && (
                  <div style={{
                    width: '100%',
                    padding: '12px 16px',
                    borderRadius: '6px',
                    background: 'rgba(207, 34, 46, 0.08)',
                    border: '1px solid rgba(207, 34, 46, 0.2)',
                    color: '#cf222e',
                    fontSize: '0.85rem'
                  }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontWeight: 600, marginBottom: '6px' }}>
                      <AlertCircle size={15} />
                      Lỗi cú pháp Mermaid
                    </div>
                    <pre style={{ margin: 0, fontSize: '0.78rem', whiteSpace: 'pre-wrap' }}>{mermaidError}</pre>
                  </div>
                )}

                {!isRenderingMermaid && !mermaidError && svgContent && (
                  <div
                    style={{
                      width: '100%',
                      overflow: 'auto',
                      display: 'flex',
                      justifyContent: 'center',
                      padding: '12px 0',
                    }}
                  >
                    <div
                      style={{
                        transform: `scale(${zoomLevel})`,
                        transformOrigin: 'top center',
                        transition: 'transform 0.12s ease-out',
                        minWidth: `${Math.round(100 * zoomLevel)}%`,
                        display: 'flex',
                        justifyContent: 'center'
                      }}
                      dangerouslySetInnerHTML={{ __html: svgContent }}
                    />
                  </div>
                )}
              </>
            )}

            {/* Recharts Render Mode */}
            {isDataChart && (
              <>
                {chartError && (
                  <div style={{
                    width: '100%',
                    padding: '12px 16px',
                    borderRadius: '6px',
                    background: 'rgba(207, 34, 46, 0.08)',
                    border: '1px solid rgba(207, 34, 46, 0.2)',
                    color: '#cf222e',
                    fontSize: '0.85rem'
                  }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontWeight: 600, marginBottom: '6px' }}>
                      <AlertCircle size={15} />
                      Lỗi hiển thị biểu đồ
                    </div>
                    <div style={{ fontSize: '0.82rem' }}>{chartError}</div>
                  </div>
                )}

                {!chartError && chartConfig && chartConfig.data && (
                  <div style={{
                    width: '100%',
                    overflow: 'auto',
                    padding: '4px',
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center'
                  }}>
                    {chartConfig.title && (
                      <div style={{
                        textAlign: 'center',
                        fontWeight: 600,
                        fontSize: '0.96rem',
                        color: 'var(--text-primary, #24292f)',
                        marginBottom: '12px'
                      }}>
                        {chartConfig.title}
                      </div>
                    )}

                    {/* Scalable & Horizontally Scrollable Chart Surface */}
                    <div style={{
                      width: `${Math.max(100, Math.round(100 * zoomLevel))}%`,
                      minWidth: `${Math.max(550, (chartConfig.data.length * 48 * zoomLevel))}px`,
                      height: isFullscreen ? Math.round(480 * Math.max(1, zoomLevel * 0.8)) : Math.round(330 * Math.max(1, zoomLevel * 0.8)),
                      transition: 'width 0.12s ease-out, height 0.12s ease-out',
                      padding: '4px'
                    }}>
                      <ResponsiveContainer width="100%" height="100%">
                        {(() => {
                          const type = chartConfig.type || 'bar';
                          const xAxis = chartConfig.xAxisKey || 'name';
                          const series = chartConfig.series || [];

                          if (type === 'line') {
                            return (
                              <LineChart data={chartConfig.data} margin={{ top: 10, right: 25, left: 10, bottom: 25 }}>
                                <CartesianGrid strokeDasharray="3 3" stroke="#e1e4e8" />
                                <XAxis dataKey={xAxis} stroke="#57606a" fontSize={12} tickLine={false} />
                                <YAxis stroke="#57606a" fontSize={12} tickLine={false} />
                                <Tooltip contentStyle={{ background: '#ffffff', borderRadius: '6px', border: '1px solid #d0d7de', fontSize: '12px', boxShadow: '0 4px 12px rgba(0,0,0,0.1)' }} />
                                <Legend wrapperStyle={{ fontSize: '12px' }} />
                                {series.map((s, idx) => (
                                  <Line
                                    key={s.key}
                                    type="monotone"
                                    dataKey={s.key}
                                    name={s.name || s.key}
                                    stroke={s.color || CHART_COLORS[idx % CHART_COLORS.length]}
                                    strokeWidth={2.5}
                                    dot={{ r: 4 }}
                                    activeDot={{ r: 6 }}
                                    isAnimationActive={false}
                                  />
                                ))}
                              </LineChart>
                            );
                          }

                          if (type === 'area') {
                            return (
                              <AreaChart data={chartConfig.data} margin={{ top: 10, right: 25, left: 10, bottom: 25 }}>
                                <CartesianGrid strokeDasharray="3 3" stroke="#e1e4e8" />
                                <XAxis dataKey={xAxis} stroke="#57606a" fontSize={12} tickLine={false} />
                                <YAxis stroke="#57606a" fontSize={12} tickLine={false} />
                                <Tooltip contentStyle={{ background: '#ffffff', borderRadius: '6px', border: '1px solid #d0d7de', fontSize: '12px', boxShadow: '0 4px 12px rgba(0,0,0,0.1)' }} />
                                <Legend wrapperStyle={{ fontSize: '12px' }} />
                                {series.map((s, idx) => {
                                  const color = s.color || CHART_COLORS[idx % CHART_COLORS.length];
                                  return (
                                    <Area
                                      key={s.key}
                                      type="monotone"
                                      dataKey={s.key}
                                      name={s.name || s.key}
                                      stroke={color}
                                      fill={color}
                                      fillOpacity={0.25}
                                      strokeWidth={2}
                                      isAnimationActive={false}
                                    />
                                  );
                                })}
                              </AreaChart>
                            );
                          }

                          if (type === 'pie') {
                            const dataKey = chartConfig.dataKey || (series[0]?.key) || 'value';
                            return (
                              <PieChart margin={{ top: 10, right: 20, left: 20, bottom: 20 }}>
                                <Tooltip contentStyle={{ background: '#ffffff', borderRadius: '6px', border: '1px solid #d0d7de', fontSize: '12px', boxShadow: '0 4px 12px rgba(0,0,0,0.1)' }} />
                                <Legend wrapperStyle={{ fontSize: '12px' }} />
                                <Pie
                                  data={chartConfig.data}
                                  dataKey={dataKey}
                                  nameKey={xAxis}
                                  cx="50%"
                                  cy="50%"
                                  outerRadius={Math.min(130, 90 * zoomLevel)}
                                  innerRadius={Math.min(60, 40 * zoomLevel)}
                                  isAnimationActive={false}
                                  label={({ name, percent }: any) => percent !== undefined ? `${name}: ${(percent * 100).toFixed(0)}%` : String(name || '')}
                                >
                                  {chartConfig.data.map((entry, index) => (
                                    <Cell key={`cell-${index}`} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                                  ))}
                                </Pie>
                              </PieChart>
                            );
                          }

                          // Default: Bar chart
                          return (
                            <BarChart data={chartConfig.data} margin={{ top: 10, right: 25, left: 10, bottom: 25 }}>
                              <CartesianGrid strokeDasharray="3 3" stroke="#e1e4e8" />
                              <XAxis dataKey={xAxis} stroke="#57606a" fontSize={12} tickLine={false} />
                              <YAxis stroke="#57606a" fontSize={12} tickLine={false} />
                              <Tooltip contentStyle={{ background: '#ffffff', borderRadius: '6px', border: '1px solid #d0d7de', fontSize: '12px', boxShadow: '0 4px 12px rgba(0,0,0,0.1)' }} />
                              <Legend wrapperStyle={{ fontSize: '12px' }} />
                              {series.map((s, idx) => (
                                <Bar
                                  key={s.key}
                                  dataKey={s.key}
                                  name={s.name || s.key}
                                  fill={s.color || CHART_COLORS[idx % CHART_COLORS.length]}
                                  radius={[4, 4, 0, 0]}
                                  isAnimationActive={false}
                                />
                              ))}
                            </BarChart>
                          );
                        })()}
                      </ResponsiveContainer>
                    </div>
                  </div>
                )}
              </>
            )}
          </>
        )}
      </div>
    </div>
  );

  if (isFullscreen) {
    return (
      <div style={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        zIndex: 9999,
        background: 'rgba(0, 0, 0, 0.65)',
        backdropFilter: 'blur(6px)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '20px'
      }}>
        {chartElement}
      </div>
    );
  }

  return chartElement;
}

export const VisualChartRenderer = React.memo(VisualChartRendererComponent, (prev, next) => {
  return prev.language === next.language && prev.code === next.code;
});
