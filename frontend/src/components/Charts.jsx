import "./Charts.css";

/* ── Sparkline for stat cards ───────────────────────────── */
export function Sparkline({ points = [], color = "var(--chart-created)", height = 34 }) {
  const width = 96;
  if (!points.length) {
    return <div className="sparkline-empty" style={{ height }} />;
  }

  const max = Math.max(...points, 1);
  const min = Math.min(...points, 0);
  const span = max - min || 1;
  const step = points.length > 1 ? width / (points.length - 1) : width;

  const coords = points.map((value, i) => {
    const x = i * step;
    const y = height - ((value - min) / span) * (height - 6) - 3;
    return [x, y];
  });

  const line = coords.map(([x, y]) => `${x},${y}`).join(" ");
  const area = `0,${height} ${line} ${width},${height}`;
  const gradientId = `spark-${String(color).replace(/[^a-zA-Z0-9]/g, "")}`;

  return (
    <svg
      className="sparkline"
      viewBox={`0 0 ${width} ${height}`}
      preserveAspectRatio="none"
      aria-hidden="true"
      stroke={color}
      fill="none"
    >
      <defs>
        <linearGradient id={gradientId} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity="0.28" />
          <stop offset="100%" stopColor={color} stopOpacity="0" />
        </linearGradient>
      </defs>
      <polygon points={area} fill={`url(#${gradientId})`} />
      <polyline
        points={line}
        fill="none"
        stroke={color}
        strokeWidth="2"
        strokeLinejoin="round"
        strokeLinecap="round"
      />
    </svg>
  );
}

/* ── Line chart for ticket trends ───────────────────────── */
export function LineChart({ labels = [], series = [], height = 220 }) {
  const width = 620;
  const pad = { top: 18, right: 16, bottom: 30, left: 34 };
  const innerW = width - pad.left - pad.right;
  const innerH = height - pad.top - pad.bottom;

  const allValues = series.flatMap((s) => s.values);
  const max = Math.max(...allValues, 4);
  const niceMax = Math.ceil(max / 4) * 4;

  const xAt = (i) =>
    pad.left +
    (labels.length > 1 ? (i / (labels.length - 1)) * innerW : innerW / 2);
  const yAt = (v) => pad.top + innerH - (v / niceMax) * innerH;

  const gridLines = [0, 0.25, 0.5, 0.75, 1];

  return (
    <svg
      className="line-chart"
      viewBox={`0 0 ${width} ${height}`}
      role="img"
      aria-label="Ticket trend line chart"
    >
      {gridLines.map((g) => {
        const y = pad.top + innerH - g * innerH;
        return (
          <g key={g}>
            <line
              x1={pad.left}
              x2={width - pad.right}
              y1={y}
              y2={y}
              stroke="var(--card-border)"
              strokeWidth="1"
              strokeDasharray="3 5"
            />
            <text x={pad.left - 9} y={y + 4} className="chart-axis-label" textAnchor="end">
              {Math.round(niceMax * g)}
            </text>
          </g>
        );
      })}

      {labels.map((label, i) => (
        <text
          key={label + i}
          x={xAt(i)}
          y={height - 8}
          className="chart-axis-label"
          textAnchor="middle"
        >
          {label}
        </text>
      ))}

      {series.map((s, si) => {
        const pts = s.values.map((v, i) => [xAt(i), yAt(v)]);
        const line = pts.map(([x, y]) => `${x},${y}`).join(" ");
        const area = `${pad.left},${pad.top + innerH} ${line} ${width - pad.right
          },${pad.top + innerH}`;
        const gid = `line-grad-${si}`;
        return (
          <g key={s.name}>
            <defs>
              <linearGradient id={gid} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={s.color} stopOpacity="0.22" />
                <stop offset="100%" stopColor={s.color} stopOpacity="0" />
              </linearGradient>
            </defs>
            <polygon points={area} fill={`url(#${gid})`} />
            <polyline
              points={line}
              fill="none"
              stroke={s.color}
              strokeWidth="2.5"
              strokeLinejoin="round"
              strokeLinecap="round"
            />
            {pts.map(([x, y], i) => (
              <circle key={i} cx={x} cy={y} r="3" fill="var(--card-bg)" stroke={s.color} strokeWidth="2" />
            ))}
          </g>
        );
      })}
    </svg>
  );
}

/* ── Donut chart for category distribution ──────────────── */
export function DonutChart({ data = [], size = 168, thickness = 22 }) {
  const total = data.reduce((sum, d) => sum + d.value, 0);
  const radius = (size - thickness) / 2;
  const circumference = 2 * Math.PI * radius;
  const center = size / 2;

  if (!total) {
    return (
      <div className="donut-empty" style={{ width: size, height: size }}>
        <span>No data</span>
      </div>
    );
  }

  let offset = 0;

  return (
    <svg
      className="donut-chart"
      width={size}
      height={size}
      viewBox={`0 0 ${size} ${size}`}
      role="img"
      aria-label="Tickets by category donut chart"
    >
      <circle
        cx={center}
        cy={center}
        r={radius}
        fill="none"
        stroke="var(--card-border-strong)"
        strokeWidth={thickness}
      />
      {data.map((slice) => {
        const fraction = slice.value / total;
        const dash = fraction * circumference;
        const el = (
          <circle
            key={slice.label}
            cx={center}
            cy={center}
            r={radius}
            fill="none"
            stroke={slice.color}
            strokeWidth={thickness}
            strokeDasharray={`${dash} ${circumference - dash}`}
            strokeDashoffset={-offset}
            strokeLinecap="butt"
            transform={`rotate(-90 ${center} ${center})`}
          />
        );
        offset += dash;
        return el;
      })}
    </svg>
  );
}
