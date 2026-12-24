---
title: Demo
hide:
  - toc
---

# Send a message in an image

Try sending a meeting spot to a friend. Choose a photo or use the sample, write a message,
then send the marked PNG as a **file**. Your friend can open it here to read the message
and recover the original grayscale image.

Everything runs in your browser. Anyone with the PNG can extract the message.

<link rel="stylesheet" href="demo.css">
<div id="rdh-demo">
<form data-ref="form">
<fieldset>
<legend>What do you want to do?</legend>
<div class="choices">
<label><input type="radio" name="mode" value="hide" checked> Hide a message</label>
<label><input type="radio" name="mode" value="reveal"> Receive a PNG</label>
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
<p class="hint">Choose the PNG your friend sent, then select Extract. If you opened their link, the method is already selected.</p>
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
<textarea id="demo-message" data-ref="message" rows="3">Meet me by the fountain at 6 🌳</textarea>
</fieldset>
<fieldset data-ref="share-row" hidden>
<label class="label" for="demo-share">Share of the capacity to fill</label>
<input type="range" id="demo-share" data-ref="share" min="1" max="100" value="50"> <output for="demo-share" data-ref="share-value">50%</output>
</fieldset>
<div class="actions">
<button type="submit" class="md-button md-button--primary" data-ref="run" disabled>Hide</button>
<p data-ref="status" role="status"></p>
</div>
</form>
<section data-ref="results" aria-label="Result" tabindex="-1" hidden>
<div data-ref="comparison">
<div class="images">
<figure><canvas data-ref="original" role="img" aria-label="Original image"></canvas><figcaption>Original image</figcaption></figure>
<figure><canvas data-ref="marked" role="img" aria-label="Stego image"></canvas><figcaption>Stego image with hidden data</figcaption></figure>
</div>
<dl data-ref="facts">
<div><dt>Hidden data</dt><dd data-ref="fact-bits"></dd></div>
<div><dt>PSNR (original vs. stego)</dt><dd data-ref="fact-psnr"></dd></div>
<div><dt>Changed</dt><dd data-ref="fact-changed"></dd></div>
<div><dt>Largest change</dt><dd data-ref="fact-largest"></dd></div>
</dl>
<div class="actions">
<button type="button" class="md-button md-button--primary" data-ref="recover">Recover</button>
<span class="hint" role="status" data-ref="recover-status">Read the hidden data and restore the original from the stego PNG.</span>
</div>
</div>
<div data-ref="recovery" tabindex="-1" hidden>
<div data-ref="extracted" hidden>
<span class="label" data-ref="extracted-label">Recovered message</span>
<pre data-ref="extracted-text" dir="auto"></pre>
</div>
<div class="images">
<figure data-ref="received-figure"><canvas data-ref="received" role="img" aria-label="Received stego image"></canvas><figcaption>Received stego image</figcaption></figure>
<figure><canvas data-ref="restored" role="img" aria-label="Recovered original image"></canvas><figcaption>Recovered original image</figcaption></figure>
</div>
<div data-ref="verification" hidden>
<span class="label">PSNR (original vs. recovered)</span>
<strong data-ref="recovered-psnr"></strong>
<p data-ref="verdict"></p>
</div>
</div>
<div data-ref="send" hidden>
<span class="label">Send the PNG to a friend</span>
<p>Send it as a file or document. Sharing as a photo can erase the message.</p>
<div class="actions">
<button type="button" class="md-button md-button--primary" data-ref="send-file" hidden>Share PNG</button>
<a class="md-button" data-ref="download">Download PNG</a>
<button type="button" class="link" data-ref="copy-link">Copy recipient link</button>
</div>
<p class="hint">Include the <a data-ref="recipient" target="_blank" rel="noopener">recipient link</a> with the file. It selects <strong data-ref="recipient-method"></strong> and contains no image or message.</p>
<p class="hint">Try it yourself by downloading the PNG and opening the link in a new tab.</p>
<p role="status" data-ref="share-status"></p>
</div>
</section>
<noscript><p>The demo needs JavaScript.</p></noscript>
</div>
<script type="module" src="demo.js"></script>

## Good to know

- Send or store the marked image only as the original PNG file. Many messaging apps and social
  networks recompress images, which destroys the hidden data and the original.
- Messages are not encrypted. Avoid sharing sensitive information.
- Colour images are converted to grayscale and large ones are reduced first. The image you get
  back is identical to that converted image.
- The page loads Python from the jsDelivr network. The demo processes your files locally. You choose whether to share the PNG.
