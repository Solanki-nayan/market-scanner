// workerUrl: address of your Cloudflare Worker (worker/worker.js) that relays delayed Yahoo quotes.
// repo / branch: used to read the scan log from GitHub when docs/data.json does not exist yet,
// and to start scans from the page (Run tab).
window.SCANNER_CONFIG = { workerUrl: "https://crimson-recipe-0295.sndesign1401.workers.dev", repo: "Solanki-nayan/market-scanner", branch: "main", workflow: "scan.yml" };
