// After deploying the Cloudflare Worker (worker/worker.js), paste its address here, e.g.
//   workerUrl: "https://scanner-quotes.yourname.workers.dev"
// repo / branch are used to read the scan log directly from GitHub when docs/data.json does not exist yet,
// and to start scans from the page (Run tab).
window.SCANNER_CONFIG = { workerUrl: "https://crimson-recipe-0295.sndesign1401.workers.dev", repo: "Solanki-nayan/market-scanner", branch: "main", workflow: "scan.yml" };
