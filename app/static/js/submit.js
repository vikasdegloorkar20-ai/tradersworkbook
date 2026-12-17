(function () {
  var emp = document.getElementById("employee");
  var task = document.getElementById("task");
  var showAll = document.getElementById("showall");
  var fileInput = document.getElementById("file-input");
  var filePreview = document.getElementById("file-preview-list");
  var fileSummary = document.getElementById("file-selection-summary");

  if (task) {
    var tasks = [];
    try {
      tasks = JSON.parse(task.dataset.tasks || "[]");
    } catch (err) {
      tasks = [];
    }

    function fill() {
      var owner = emp ? emp.value : "";
      var keep = task.dataset.selected || task.value;
      task.innerHTML = "";

      var first = document.createElement("option");
      first.value = "";
      first.textContent = "Choose a task";
      task.appendChild(first);

      tasks
        .filter(function (t) {
          return (showAll && showAll.checked) || !owner || t.owner === owner;
        })
        .forEach(function (t) {
          var opt = document.createElement("option");
          opt.value = t.id;
          opt.textContent = t.id + ": " + t.name;
          if (t.id === keep) {
            opt.selected = true;
          }
          task.appendChild(opt);
        });
    }

    if (emp) {
      emp.addEventListener("change", function () {
        task.dataset.selected = "";
        fill();
      });
    }
    if (showAll) {
      showAll.addEventListener("change", fill);
    }
    fill();
  }

  function formatSize(bytes) {
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
    return (bytes / (1024 * 1024)).toFixed(1) + " MB";
  }

  if (fileInput && filePreview) {
    fileInput.addEventListener("change", function () {
      filePreview.innerHTML = "";
      var files = Array.prototype.slice.call(fileInput.files || []);
      if (!files.length) {
        if (fileSummary) fileSummary.textContent = "";
        return;
      }
      var total = 0;
      files.forEach(function (f) {
        total += f.size;
        var li = document.createElement("li");
        var nameSpan = document.createElement("span");
        nameSpan.textContent = f.name;
        var sizeSpan = document.createElement("span");
        sizeSpan.className = "muted num";
        sizeSpan.textContent = formatSize(f.size);
        li.appendChild(nameSpan);
        li.appendChild(sizeSpan);
        filePreview.appendChild(li);
      });
      if (fileSummary) {
        fileSummary.textContent =
          files.length + " file" + (files.length === 1 ? "" : "s") + " selected (" + formatSize(total) + " total).";
      }
    });
  }
})();
