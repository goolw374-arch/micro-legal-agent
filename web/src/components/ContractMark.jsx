export default function ContractMark({ className = "" }) {
  return (
    <svg
      className={className}
      viewBox="0 0 64 76"
      role="img"
      aria-label="安居签合同审查"
    >
      <rect
        x="3"
        y="2"
        width="58"
        height="72"
        rx="8"
        fill="#FFFDF8"
        stroke="#0E5A57"
        strokeWidth="2.5"
      />
      <rect x="12" y="12" width="24" height="4" rx="2" fill="#2F6F8F" />
      <circle cx="50" cy="14" r="5" fill="#B83A2D" />
      <rect x="12" y="24" width="40" height="3" rx="1.5" fill="#D8D1C4" />
      <rect x="12" y="32" width="32" height="3" rx="1.5" fill="#D8D1C4" />
      <rect x="12" y="42" width="3" height="7" rx="1" fill="#B83A2D" />
      <rect x="19" y="44" width="31" height="3" rx="1.5" fill="#D8D1C4" />
      <rect x="12" y="53" width="3" height="7" rx="1" fill="#C8A15A" />
      <rect x="19" y="55" width="25" height="3" rx="1.5" fill="#D8D1C4" />
      <rect x="12" y="64" width="3" height="7" rx="1" fill="#0E5A57" />
      <rect x="19" y="66" width="19" height="3" rx="1.5" fill="#D8D1C4" />
      <g transform="rotate(-8 47 65)">
        <rect
          x="36"
          y="58"
          width="22"
          height="14"
          rx="3"
          fill="none"
          stroke="#B83A2D"
          strokeWidth="1.6"
        />
        <text
          x="47"
          y="67.5"
          textAnchor="middle"
          fontSize="6.5"
          fontWeight="700"
          fill="#B83A2D"
        >
          已审
        </text>
      </g>
    </svg>
  );
}
