import React from "react";

export default class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { error: null };
  }

  static getDerivedStateFromError(error) {
    return { error };
  }

  render() {
    if (this.state.error) {
      return (
        <div style={{ padding: "48px", fontFamily: "sans-serif", color: "#1e2a2b" }}>
          <h1 style={{ fontFamily: "serif" }}>页面出错了</h1>
          <pre style={{ whiteSpace: "pre-wrap", color: "#b83a2d", fontSize: "13px" }}>
            {String(this.state.error?.stack || this.state.error)}
          </pre>
        </div>
      );
    }
    return this.props.children;
  }
}
