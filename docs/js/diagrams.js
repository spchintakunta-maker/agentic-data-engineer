if (window.mermaid) {
  window.mermaid.initialize({ startOnLoad: false, theme: "dark", securityLevel: "strict" });
  window.mermaid.run({ querySelector: ".mermaid" }).catch(console.error);
}
