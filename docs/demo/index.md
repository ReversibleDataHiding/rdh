---
title: Demo
hide:
  - toc
---

# Demo

Hide data in an image, then get back both the data and the exact original. Your images stay on
your device: everything runs in your browser.

<link rel="stylesheet" href="demo.css">
<div id="rdh-demo">
<form data-ref="form">
<fieldset>
<legend>What do you want to do?</legend>
<div class="choices">
<label><input type="radio" name="mode" value="hide" checked> Hide data in an image</label>
<label><input type="radio" name="mode" value="reveal"> Extract data from a marked image</label>
</div>
</fieldset>
<div class="controls">
<fieldset data-mode="hide">
<label class="label" for="demo-cover">Image</label>
<input type="file" id="demo-cover" data-ref="cover-file" accept="image/*,.tif,.tiff,.bmp">
<p class="hint"><span data-ref="cover-name">No image yet.</span> <button type="button" class="link" data-ref="sample">Use the sample image</button></p>
</fieldset>
<fieldset data-mode="reveal" hidden>
<label class="label" for="demo-marked">Marked image</label>
<input type="file" id="demo-marked" data-ref="marked-file" accept=".png,.tif,.tiff,.bmp">
<p class="hint">Use the PNG file exactly as it was downloaded, and the method that made it.</p>
</fieldset>
<fieldset>
<label class="label" for="demo-method">Method</label>
<select id="demo-method" data-ref="method">
<option value="PredictionErrorExpansion">Prediction-error expansion</option>
<option value="PixelValueOrdering">Pixel-value ordering</option>
<option value="DifferenceExpansion">Difference expansion</option>
<option value="HistogramShifting">Histogram shifting</option>
</select>
<p class="hint" data-mode="hide" data-ref="capacity"></p>
</fieldset>
</div>
<fieldset data-mode="hide">
<legend>Data to hide</legend>
<div class="choices">
<label><input type="radio" name="source" value="message" checked> A message</label>
<label><input type="radio" name="source" value="random"> Random data, to see the distortion</label>
</div>
</fieldset>
<fieldset data-ref="message-row">
<label class="label" for="demo-message">Message</label>
<textarea id="demo-message" data-ref="message" rows="3">The original image comes back bit for bit.</textarea>
</fieldset>
<fieldset data-ref="share-row" hidden>
<label class="label" for="demo-share">Share of the capacity to fill</label>
<input type="range" id="demo-share" data-ref="share" min="1" max="100" value="50"> <output for="demo-share" data-ref="share-value">50%</output>
</fieldset>
<div class="actions">
<button type="submit" class="md-button md-button--primary" data-ref="run" disabled>Hide and recover</button>
<p data-ref="status" role="status"></p>
</div>
</form>
<section data-ref="results" aria-label="Result" hidden>
<p data-ref="verdict"></p>
<div data-ref="extracted" hidden>
<span class="label">Hidden data</span>
<pre data-ref="extracted-text"></pre>
</div>
<dl data-ref="facts">
<div><dt>Hidden data</dt><dd data-ref="fact-bits"></dd></div>
<div><dt>PSNR</dt><dd data-ref="fact-psnr"></dd></div>
<div><dt>Changed</dt><dd data-ref="fact-changed"></dd></div>
<div><dt>Largest change</dt><dd data-ref="fact-largest"></dd></div>
</dl>
<div class="images">
<figure data-ref="figure-original"><canvas data-ref="original" role="img" aria-label="Original image"></canvas><figcaption>Original</figcaption></figure>
<figure><canvas data-ref="marked" role="img" aria-label="Marked image"></canvas><figcaption>Marked, with the hidden data</figcaption></figure>
<figure data-ref="figure-changes"><canvas data-ref="changes" role="img" aria-label="Map of changed pixels"></canvas><figcaption>Changed pixels: <span class="key up"></span>brighter <span class="key down"></span>darker</figcaption></figure>
<figure><canvas data-ref="restored" role="img" aria-label="Restored image"></canvas><figcaption>Restored from the marked image</figcaption></figure>
</div>
<p><a class="md-button" data-ref="download" hidden>Download the marked image</a></p>
</section>
<noscript><p>The demo needs JavaScript.</p></noscript>
</div>
<script type="module" src="demo.js"></script>

## Good to know

- Send or store the marked image only as the original PNG file. Many messaging apps and social
  networks recompress images, which destroys the hidden data and the original.
- The data is hidden but not encrypted. Anyone with this page can extract it.
- Colour images are converted to grayscale and large ones are reduced first. The image you get
  back is identical to that converted image.
- The page loads Python from the jsDelivr network. Your images and messages are not sent anywhere.
