<p align="center"><a href="https://github.com/AnsFahad?tab=repositories"><img src="./assets/hero.svg" width="100%" alt="Abu Fahad Ansari — Systems &amp; AI Profile" /></a></p>

<p align="center"><a href="https://www.linkedin.com/in/abu-fahad-ansari-2a3a91278/"><img src="./assets/btn-linkedin.svg" alt="LinkedIn" /></a>&nbsp;&nbsp;<a href="mailto:abufahad.sts@gmail.com"><img src="./assets/btn-email.svg" alt="Email" /></a>&nbsp;&nbsp;<a href="https://drive.google.com/file/d/1eyxDJopOHC9DsTg4Q47BpZaAvSXJ8CPz/view?usp=drivesdk"><img src="./assets/btn-resume.svg" alt="Resume" /></a></p>

<p align="center"><a href="https://github.com/AnsFahad/QWERTY-Autonomous-Vision-Framework"><img src="./assets/card-qwerty.svg" width="49%" alt="QWERTY: find incidents in video from a prompt or a photo" /></a>&nbsp;<a href="https://github.com/AnsFahad/Aura-Live-Streaming-Voice-Agent"><img src="./assets/card-aura.svg" width="49%" alt="Aura: low-latency streaming voice agent" /></a></p>

<p align="center"><a href="https://github.com/AnsFahad/customer-audience-engine"><img src="./assets/card-pulsestack.svg" width="49%" alt="PulseStack CDP: real-time customer data platform" /></a>&nbsp;<a href="https://github.com/AnsFahad/AutoQuest"><img src="./assets/card-autoquest.svg" width="49%" alt="AutoQuest: sim-to-real vision-language-action robot arm stack" /></a></p>

<p align="center"><sub>Expand a project for its pipeline, benchmarks and sources.</sub></p>

<details>
<summary><b>QWERTY</b> · search video by describing what happened</summary>
<br />
<p align="center"><img src="./assets/flow-qwerty.svg" width="100%" alt="QWERTY pipeline" /></p>
<table>
<tr><th>What</th><th>Result</th><th>Source</th></tr>
<tr><td>Speed</td><td>30 FPS at 1080p, 25 ms p50 per frame (RTX 3050 laptop, 4 GB)</td><td><a href="https://github.com/AnsFahad/QWERTY-Autonomous-Vision-Framework#presets-and-speed">Presets and speed</a></td></tr>
<tr><td>Fixed-camera incidents</td><td>6 of 6 found, 0.85 precision by alert (8 clips, VLM verification on)</td><td><a href="https://github.com/AnsFahad/QWERTY-Autonomous-Vision-Framework#accuracy-and-limitations">Accuracy</a></td></tr>
<tr><td>Known limit</td><td>Dashcam collision search is not reliable yet; this is what I am training for now</td><td><a href="https://github.com/AnsFahad/QWERTY-Autonomous-Vision-Framework#accuracy-and-limitations">Limitations</a></td></tr>
</table>
<pre lang="bash">python scripts/qwerty_search.py --video clip.mp4 --prompt "car collision" --camera cctv --local-only</pre>
<p>With <code>--local-only</code>, no frame leaves the machine.</p>
</details>

<details>
<summary><b>Aura</b> · a voice agent you can interrupt</summary>
<br />
<p align="center"><img src="./assets/flow-aura.svg" width="100%" alt="Aura pipeline" /></p>
<table>
<tr><th>What</th><th>Result</th><th>Source</th></tr>
<tr><td>First audio</td><td>Under 500 ms, by sending each clause to speech as soon as it forms</td><td><a href="https://github.com/AnsFahad/Aura-Live-Streaming-Voice-Agent#how-sentence-boundary-buffering-sbb-achieves-500ms-latency">How it works</a></td></tr>
<tr><td>Concurrency</td><td>100 simultaneous WebSocket audio sessions</td><td><a href="https://github.com/AnsFahad/Aura-Live-Streaming-Voice-Agent/blob/main/scripts/benchmark_concurrency.py">benchmark_concurrency.py</a></td></tr>
<tr><td>Barge-in</td><td>Silero VAD on every 32 ms frame cancels speech mid-sentence</td><td><a href="https://github.com/AnsFahad/Aura-Live-Streaming-Voice-Agent/blob/main/app/vad/silero.py">silero.py</a></td></tr>
</table>
<pre lang="bash">python -m uvicorn app.main:app --port 8000
python scripts/benchmark_concurrency.py</pre>
<p>Runs without API keys in an offline simulation mode.</p>
</details>

<details>
<summary><b>PulseStack CDP</b> · audience queries that stay fast as events grow</summary>
<br />
<p align="center"><img src="./assets/flow-pulsestack.svg" width="100%" alt="PulseStack CDP pipeline" /></p>
<table>
<tr><th>What</th><th>Result</th><th>Source</th></tr>
<tr><td>Audience query</td><td>153.43 ms to 3.67 ms p50 over 1M events (41.8x)</td><td><a href="https://github.com/AnsFahad/customer-audience-engine/blob/main/docs/benchmark-report.md">Benchmark report</a></td></tr>
<tr><td>Cached preview</td><td>144.33 ms to 2.54 ms p50 with Redis (56.8x)</td><td><a href="https://github.com/AnsFahad/customer-audience-engine/blob/main/docs/benchmark-report.md">Benchmark report</a></td></tr>
<tr><td>Cold storage</td><td>2.42 GiB to 168 MiB for 11M events as Parquet (14.7x)</td><td><a href="https://github.com/AnsFahad/customer-audience-engine#verified-multi-engine-benchmark-results">Results table</a></td></tr>
</table>
<pre lang="bash">docker compose up -d</pre>
<p>Starts PostgreSQL, Redis, Redpanda and Pinot. <a href="https://github.com/AnsFahad/customer-audience-engine#run-it">Full setup</a>.</p>
</details>

<details>
<summary><b>AutoQuest</b> · from VR teleoperation to robot arm control</summary>
<br />
<p align="center"><img src="./assets/flow-autoquest.svg" width="100%" alt="AutoQuest pipeline" /></p>
<table>
<tr><th>What</th><th>Result</th><th>Source</th></tr>
<tr><td>Control stream</td><td>30.06 FPS over UDP loopback, 60 of 60 packets valid</td><td><a href="https://github.com/AnsFahad/AutoQuest#2-verified-cpu-benchmark--telemetry">Telemetry</a></td></tr>
<tr><td>ONNX export</td><td>Within 2.98e-8 of PyTorch</td><td><a href="https://github.com/AnsFahad/AutoQuest/blob/master/scripts/export_onnx.py">export_onnx.py</a></td></tr>
<tr><td>Test setup</td><td>CPU run with the small fallback policy, not the full SmolVLA model</td><td><a href="https://github.com/AnsFahad/AutoQuest#2-verified-cpu-benchmark--telemetry">Benchmark notes</a></td></tr>
</table>
<pre lang="bash">python scripts/run_realtime_udp.py --loopback --frames 60</pre>
<p>Needs an exported policy first. <a href="https://github.com/AnsFahad/AutoQuest#1-python-setup--local-cpu-verification">Setup steps</a>.</p>
</details>

<p align="center"><a href="https://www.linkedin.com/in/abu-fahad-ansari-2a3a91278/"><img src="./assets/experience.svg" width="100%" alt="Experience and Honors" /></a></p>

<p align="center"><a href="https://github.com/AnsFahad?tab=repositories"><img src="./assets/stack.svg" width="100%" alt="Architecture Stack" /></a></p>

<p align="center"><a href="mailto:abufahad.sts@gmail.com?subject=2027%20SWE%20%2F%20AI-ML%20role"><img src="./assets/footer.svg" width="100%" alt="Open to 2027 SWE and AI-ML Roles" /></a></p>
