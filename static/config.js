window.EDULEAP_API_BASE_URL = window.EDULEAP_API_BASE_URL || (
    ["127.0.0.1", "localhost"].includes(window.location.hostname) && window.location.port && window.location.port !== "5000"
        ? `${window.location.protocol}//${window.location.hostname}:5000`
        : ""
);
