let map;
let currentUploadedFilename = null;
let currentUploadedImageURL = null;
let tempMarker = null;

document.addEventListener("DOMContentLoaded", function () {
  // initialize map centered on a demo coordinate (you can change)
  const startLat = 12.823; // SRM / Chennai demo coords
  const startLon = 80.045;
  map = L.map("map").setView([startLat, startLon], 14);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19
  }).addTo(map);

  // refresh markers on load
  loadMarkers();

  // inside DOMContentLoaded upload handler: replace previous fetch code with this:

document.getElementById("uploadForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fileInput = document.getElementById("imageInput");
  if (!fileInput.files || fileInput.files.length === 0) {
    alert("Please choose an image file");
    return;
  }
  const fd = new FormData();
  fd.append("image", fileInput.files[0]);
  fd.append("note", document.getElementById("note").value || "");

  setStatus("Uploading image and running detection (may take a few seconds)...");
  const res = await fetch("/api/upload", { method: "POST", body: fd });
  const j = await res.json();

  if (j.error) {
    setStatus("Error: " + j.error);
    return;
  }

  if (j.status === "needs_location") {
    // show original + annotated preview
    currentUploadedFilename = j.filename;
    currentUploadedImageURL = j.image_url;
    document.getElementById("previewImage").src = j.annotated_url || j.image_url;
    setStatus("Detection complete. Click on image or click map to set location. You can review detected objects below.");

    // show detection list in a simple overlay (create or update a div)
    renderDetectionsList(j.detections);
    enableImageClickForLocation();
  } else {
    setStatus("Unexpected response: " + JSON.stringify(j));
  }
});

function renderDetectionsList(detections) {
  let wrap = document.getElementById("detectionList");
  if (!wrap) {
    wrap = document.createElement("div");
    wrap.id = "detectionList";
    document.querySelector(".card").appendChild(wrap);
  }
  if (!detections || detections.length === 0) {
    wrap.innerHTML = "<p>No objects detected.</p>";
    return;
  }
  let html = "<h4>Detections:</h4><ul>";
  detections.forEach((d, idx) => {
    // Show only common vehicle classes
    html += `<li>
      <b>${d.class_name}</b> (conf: ${d.conf})
      <br/> bbox: [${d.bbox.join(", ")}]
      </li>`;
  });
  html += "</ul><p>You can mark the location on the map; later we will allow drawing No-Parking polygons to auto-evaluate which detected vehicles are violating.</p>";
  wrap.innerHTML = html;
}


  // refresh button
  document.getElementById("refreshBtn").addEventListener("click", loadMarkers);

  // map click handler: if an image was uploaded and waiting for location, allow map click
  map.on("click", function (e) {
    if (!currentUploadedFilename) return;
    const lat = e.latlng.lat;
    const lon = e.latlng.lng;
    confirmLocationForUploadedImage(currentUploadedFilename, lat, lon);
  });
});

function setStatus(msg) {
  const el = document.getElementById("uploadStatus");
  el.innerText = msg;
}

function enableImageClickForLocation() {
  const preview = document.getElementById("previewImage");
  preview.style.cursor = "crosshair";

  preview.onclick = async function (ev) {
    // compute click proportionally to image and translate to map point via user input
    // Simpler: ask user to click map instead, or convert by showing a prompt
    const ok = confirm("You clicked the image. Do you want to set location by clicking on the map instead? (Press Cancel to set coordinates manually)");
    if (ok) {
      setStatus("Now click on the map to set the location for this image.");
      return;
    } else {
      const latPrompt = prompt("Enter latitude (decimal)");
      const lonPrompt = prompt("Enter longitude (decimal)");
      const lat = parseFloat(latPrompt);
      const lon = parseFloat(lonPrompt);
      if (isNaN(lat) || isNaN(lon)) {
        alert("Invalid coordinates");
        return;
      }
      confirmLocationForUploadedImage(currentUploadedFilename, lat, lon);
    }
  };
}

async function confirmLocationForUploadedImage(filename, lat, lon) {
  setStatus("Saving location...");
  const payload = { filename: filename, lat: lat, lon: lon, note: document.getElementById("note").value || "" };
  const res = await fetch("/api/confirm_location", {
    method: "POST", body: JSON.stringify(payload),
    headers: {"Content-Type": "application/json"}
  });
  const j = await res.json();
  if (j.status === "ok") {
    setStatus("Violation recorded.");
    currentUploadedFilename = null;
    document.getElementById("previewImage").src = "";
    loadMarkers();
  } else {
    setStatus("Error saving location: " + JSON.stringify(j));
  }
}

async function loadMarkers() {
  const res = await fetch("/api/violations");
  const data = await res.json();
  // clear all markers by re-creating the map layer (simple approach)
  // remove all layers except the tile layer
  map.eachLayer(function(layer) {
    if (layer && layer.options && layer.options.pane !== "tilePane") {
      map.removeLayer(layer);
    }
  });
  // re-add markers
  data.forEach(item => {
    const marker = L.marker([item.lat, item.lon]).addTo(map);
    const html = `<div>
                    <b>Violation #${item.id}</b><br/>
                    ${item.note ? `<i>${escapeHtml(item.note)}</i><br/>` : ""}
                    <img src="${item.image_url}" width="200"><br/>
                    <small>${item.timestamp}</small>
                  </div>`;
    marker.bindPopup(html);
  });
}

function escapeHtml(unsafe) {
  return unsafe ? unsafe.replace(/[&<"'>]/g, function (m) { return ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#039;'})[m]; }) : "";
}
