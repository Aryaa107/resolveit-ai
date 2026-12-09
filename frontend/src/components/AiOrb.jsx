import "./AiOrb.css";

/*
  Decorative AI illustration: a glowing holographic "neural" orb.
  Pure inline SVG so there are no extra asset or dependency needs.
*/
export default function AiOrb() {
  return (
    <div className="ai-orb" aria-hidden="true">
      <svg viewBox="0 0 320 320" className="ai-orb-svg">
        <defs>
          <radialGradient id="orbGlow" cx="50%" cy="45%" r="55%">
            <stop offset="0%" stopColor="#FFE3EF" stopOpacity="0.95" />
            <stop offset="45%" stopColor="#F1B9D1" stopOpacity="0.55" />
            <stop offset="100%" stopColor="#DDA9BE" stopOpacity="0" />
          </radialGradient>
          <radialGradient id="orbCore" cx="42%" cy="38%" r="60%">
            <stop offset="0%" stopColor="#FFFFFF" />
            <stop offset="60%" stopColor="#F7D4E3" />
            <stop offset="100%" stopColor="#D98BAE" />
          </radialGradient>
          <linearGradient id="ringGrad" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#FFFFFF" stopOpacity="0.85" />
            <stop offset="100%" stopColor="#F3C4D8" stopOpacity="0.25" />
          </linearGradient>
          <filter id="softGlow" x="-40%" y="-40%" width="180%" height="180%">
            <feGaussianBlur stdDeviation="6" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>

        {/* ambient glow */}
        <circle cx="160" cy="150" r="150" fill="url(#orbGlow)" />

        {/* orbit rings */}
        <ellipse
          cx="160"
          cy="158"
          rx="132"
          ry="52"
          fill="none"
          stroke="url(#ringGrad)"
          strokeWidth="1.4"
          transform="rotate(-22 160 158)"
        />
        <ellipse
          cx="160"
          cy="158"
          rx="120"
          ry="46"
          fill="none"
          stroke="url(#ringGrad)"
          strokeWidth="1"
          transform="rotate(28 160 158)"
        />

        {/* core orb */}
        <circle
          cx="160"
          cy="150"
          r="62"
          fill="url(#orbCore)"
          filter="url(#softGlow)"
        />
        <circle
          cx="160"
          cy="150"
          r="62"
          fill="none"
          stroke="#FFFFFF"
          strokeOpacity="0.6"
          strokeWidth="1"
        />

        {/* neural nodes + connections */}
        <g stroke="#B76E92" strokeWidth="1.1" strokeOpacity="0.55">
          <line x1="160" y1="150" x2="108" y2="112" />
          <line x1="160" y1="150" x2="214" y2="118" />
          <line x1="160" y1="150" x2="120" y2="196" />
          <line x1="160" y1="150" x2="206" y2="192" />
          <line x1="160" y1="150" x2="160" y2="98" />
          <line x1="108" y1="112" x2="214" y2="118" />
          <line x1="120" y1="196" x2="206" y2="192" />
        </g>

        <g fill="#FFFFFF">
          <circle cx="108" cy="112" r="5" />
          <circle cx="214" cy="118" r="5" />
          <circle cx="120" cy="196" r="5" />
          <circle cx="206" cy="192" r="5" />
          <circle cx="160" cy="98" r="4.5" />
        </g>
        <g fill="#A65D80">
          <circle cx="108" cy="112" r="2.4" />
          <circle cx="214" cy="118" r="2.4" />
          <circle cx="120" cy="196" r="2.4" />
          <circle cx="206" cy="192" r="2.4" />
        </g>

        {/* orbiting dots */}
        <circle cx="286" cy="128" r="6" fill="#FFFFFF" filter="url(#softGlow)" />
        <circle cx="46" cy="176" r="5" fill="#F7D4E3" filter="url(#softGlow)" />
        <circle cx="232" cy="252" r="4" fill="#FFFFFF" filter="url(#softGlow)" />
      </svg>
    </div>
  );
}
