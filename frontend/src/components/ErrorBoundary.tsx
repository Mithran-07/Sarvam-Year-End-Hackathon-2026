import { Component, type ErrorInfo, type ReactNode } from "react";

interface State {
  hasError: boolean;
}

export class ErrorBoundary extends Component<{ children: ReactNode; onHome: () => void }, State> {
  state: State = { hasError: false };

  static getDerivedStateFromError(): State {
    return { hasError: true };
  }

  componentDidCatch(_error: Error, _info: ErrorInfo) {
    // Deliberately suppress raw stack details from the UI.
  }

  render() {
    if (this.state.hasError) {
      return (
        <main className="container page-shell" style={{ textAlign: "center", paddingBlock: 96 }}>
          <span className="prov-tag unavailable">Safe recovery</span>
          <h1 className="page-title">Something interrupted this view</h1>
          <p className="page-subtitle" style={{ margin: "12px auto 24px" }}>
            No external action was taken. Return home to continue exploring Viveka AI offline.
          </p>
          <button
            className="btn btn-primary"
            type="button"
            onClick={() => {
              this.setState({ hasError: false });
              this.props.onHome();
            }}
          >
            Back to Home
          </button>
        </main>
      );
    }
    return this.props.children;
  }
}
