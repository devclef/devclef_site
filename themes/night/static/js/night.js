(function () {
  "use strict";
  if (typeof document === "undefined" || typeof navigator === "undefined" || !navigator.clipboard) {
    return;
  }
  var blocks = document.querySelectorAll("figure.code-block");
  Array.prototype.forEach.call(blocks, function (block) {
    var code = block.querySelector("pre code");
    var header = block.querySelector("figcaption");
    if (!code || !header || block.querySelector(".code-copy")) {
      return;
    }
    var button = document.createElement("button");
    button.type = "button";
    button.className = "code-copy";
    button.textContent = "Copy";
    function reset() {
      setTimeout(function () { button.textContent = "Copy"; }, 2000);
    }
    button.addEventListener("click", function () {
      navigator.clipboard.writeText(code.textContent).then(function () {
        button.textContent = "Copied";
        reset();
      }, function () {
        button.textContent = "Copy failed";
        reset();
      });
    });
    header.appendChild(button);
  });
})();
