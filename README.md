<p align="center"><a href="https://github.com/AnsFahad?tab=repositories"><picture><source media="(max-width: 640px)" srcset="./assets/hero-sm.svg" /><img src="./assets/hero.svg" width="100%" alt="Abu Fahad Ansari: AI/ML and backend engineer. An isometric world with one station per project." /></picture></a></p>

<p align="center"><a href="https://www.linkedin.com/in/abu-fahad-ansari-2a3a91278/"><img src="./assets/btn-linkedin.svg" alt="LinkedIn" /></a>&nbsp;&nbsp;<a href="mailto:abufahad.sts@gmail.com"><img src="./assets/btn-email.svg" alt="Email" /></a>&nbsp;&nbsp;<a href="https://drive.google.com/file/d/1eyxDJopOHC9DsTg4Q47BpZaAvSXJ8CPz/view?usp=drivesdk"><img src="./assets/btn-resume.svg" alt="Resume" /></a></p>

<p align="center"><a href="https://github.com/AnsFahad/QWERTY-Autonomous-Vision-Framework"><picture><source media="(max-width: 640px)" srcset="./assets/card-qwerty-sm.svg" /><img src="./assets/card-qwerty.svg" width="49%" alt="QWERTY: find incidents in video from a prompt or a photo" /></picture></a>&nbsp;<a href="https://github.com/AnsFahad/Aura-Live-Streaming-Voice-Agent"><picture><source media="(max-width: 640px)" srcset="./assets/card-aura-sm.svg" /><img src="./assets/card-aura.svg" width="49%" alt="Aura: a voice agent you can interrupt mid-sentence" /></picture></a></p>

<p align="center"><a href="https://github.com/AnsFahad/customer-audience-engine"><picture><source media="(max-width: 640px)" srcset="./assets/card-pulsestack-sm.svg" /><img src="./assets/card-pulsestack.svg" width="49%" alt="PulseStack CDP: customer data platform with an 11M-row warehouse" /></picture></a>&nbsp;<a href="https://github.com/AnsFahad/AutoQuest"><picture><source media="(max-width: 640px)" srcset="./assets/card-autoquest-sm.svg" /><img src="./assets/card-autoquest.svg" width="49%" alt="AutoQuest: vision-language-action stack for a 6-DoF arm" /></picture></a></p>

<details>
<summary><picture><source media="(max-width: 640px)" srcset="./assets/tab-qwerty-sm.svg" /><img src="./assets/tab-qwerty.svg" width="92%" alt="Mission 1, QWERTY: search video by describing what happened" /></picture></summary>
<br />
<p align="center"><picture><source media="(max-width: 640px)" srcset="./assets/mission-qwerty-sm.svg" /><img src="./assets/mission-qwerty.svg" width="100%" alt="Mission 1, QWERTY: search video by describing what happened" /></picture></p>
<p><b>Check the numbers:</b> <a href="https://github.com/AnsFahad/QWERTY-Autonomous-Vision-Framework#presets-and-speed">speed</a> · <a href="https://github.com/AnsFahad/QWERTY-Autonomous-Vision-Framework#accuracy-and-limitations">accuracy and limits</a></p>
<pre lang="bash">python scripts/qwerty_search.py --video clip.mp4 --prompt "car collision" --camera cctv --local-only</pre>
<p>With <code>--local-only</code>, no frame leaves the machine. Dashcam collision search is not reliable yet, and it is what I am training for now.</p>
</details>

<details>
<summary><picture><source media="(max-width: 640px)" srcset="./assets/tab-aura-sm.svg" /><img src="./assets/tab-aura.svg" width="92%" alt="Mission 2, Aura: a voice agent you can interrupt" /></picture></summary>
<br />
<p align="center"><picture><source media="(max-width: 640px)" srcset="./assets/mission-aura-sm.svg" /><img src="./assets/mission-aura.svg" width="100%" alt="Mission 2, Aura: a voice agent you can interrupt" /></picture></p>
<p><b>Check the numbers:</b> <a href="https://github.com/AnsFahad/Aura-Live-Streaming-Voice-Agent#how-sentence-boundary-buffering-sbb-achieves-500ms-latency">how it gets under 500 ms</a> · <a href="https://github.com/AnsFahad/Aura-Live-Streaming-Voice-Agent/blob/main/scripts/benchmark_concurrency.py">100-session benchmark</a> · <a href="https://github.com/AnsFahad/Aura-Live-Streaming-Voice-Agent/blob/main/app/vad/silero.py">interruption code</a></p>
<pre lang="bash">python -m uvicorn app.main:app --port 8000
python scripts/benchmark_concurrency.py</pre>
<p>Runs without API keys in an offline simulation mode.</p>
</details>

<details>
<summary><picture><source media="(max-width: 640px)" srcset="./assets/tab-pulsestack-sm.svg" /><img src="./assets/tab-pulsestack.svg" width="92%" alt="Mission 3, PulseStack CDP: audience queries that stay fast as events grow" /></picture></summary>
<br />
<p align="center"><picture><source media="(max-width: 640px)" srcset="./assets/mission-pulsestack-sm.svg" /><img src="./assets/mission-pulsestack.svg" width="100%" alt="Mission 3, PulseStack CDP: audience queries that stay fast as events grow" /></picture></p>
<p><b>Check the numbers:</b> <a href="https://github.com/AnsFahad/customer-audience-engine/blob/main/docs/benchmark-report.md">benchmark report</a> · <a href="https://github.com/AnsFahad/customer-audience-engine#verified-multi-engine-benchmark-results">results table</a></p>
<pre lang="bash">docker compose up -d</pre>
<p>Starts PostgreSQL, Redis, Redpanda and Pinot. <a href="https://github.com/AnsFahad/customer-audience-engine#run-it">Full setup</a>.</p>
</details>

<details>
<summary><picture><source media="(max-width: 640px)" srcset="./assets/tab-autoquest-sm.svg" /><img src="./assets/tab-autoquest.svg" width="92%" alt="Mission 4, AutoQuest: from VR teleoperation to robot arm control" /></picture></summary>
<br />
<p align="center"><picture><source media="(max-width: 640px)" srcset="./assets/mission-autoquest-sm.svg" /><img src="./assets/mission-autoquest.svg" width="100%" alt="Mission 4, AutoQuest: from VR teleoperation to robot arm control" /></picture></p>
<p><b>Check the numbers:</b> <a href="https://github.com/AnsFahad/AutoQuest#2-verified-cpu-benchmark--telemetry">telemetry</a> · <a href="https://github.com/AnsFahad/AutoQuest/blob/master/scripts/export_onnx.py">ONNX check</a></p>
<pre lang="bash">python scripts/run_realtime_udp.py --loopback --frames 60</pre>
<p>Needs an exported policy first. <a href="https://github.com/AnsFahad/AutoQuest#1-python-setup--local-cpu-verification">Setup steps</a>.</p>
</details>

<p align="center"><picture><source media="(max-width: 640px)" srcset="./assets/game-sm.svg" /><img src="./assets/game.svg" width="100%" alt="Think like an engineer: four real problems from these projects. Pick what you would do." /></picture></p>

<details>
<summary><picture><source media="(max-width: 640px)" srcset="./assets/round-1-sm.svg" /><img src="./assets/round-1.svg" width="92%" alt="Round 1: an audience query takes 153 ms over 1M events. Your move?" /></picture></summary>
<br />
<details name="round-1">
<summary><kbd>A</kbd>&nbsp; Cache it in Redis</summary>
<p><picture><img src="./assets/miss.svg" alt="Try another" /></picture></p>
<p>Repeats drop to 2.54 ms, but the first run still takes 144 ms. Fix the query, then cache it.</p>
</details>
<details name="round-1">
<summary><kbd>B</kbd>&nbsp; Partition by month and add the right indexes</summary>
<p><picture><img src="./assets/win.svg" alt="Level cleared" /></picture></p>
<p>153.43 ms to 3.67 ms p50. PostgreSQL skips the months it does not need. <a href="https://github.com/AnsFahad/customer-audience-engine/blob/main/docs/benchmark-report.md">See the query plans</a>.</p>
</details>
<details name="round-1">
<summary><kbd>C</kbd>&nbsp; Buy a bigger server</summary>
<p><picture><img src="./assets/miss.svg" alt="Try another" /></picture></p>
<p>It would still read every row. The query plan is the problem, not the machine.</p>
</details>
</details>

<details>
<summary><picture><source media="(max-width: 640px)" srcset="./assets/round-2-sm.svg" /><img src="./assets/round-2.svg" width="92%" alt="Round 2: run speech, LLM and voice in sequence and users wait 3 s. Your move?" /></picture></summary>
<br />
<details name="round-2">
<summary><kbd>A</kbd>&nbsp; Switch to a faster model</summary>
<p><picture><img src="./assets/miss.svg" alt="Try another" /></picture></p>
<p>The model already starts answering in about 120 ms. The wait comes from each stage waiting for the one before it.</p>
</details>
<details name="round-2">
<summary><kbd>B</kbd>&nbsp; Play a filler sound</summary>
<p><picture><img src="./assets/miss.svg" alt="Try another" /></picture></p>
<p>That hides the delay. It does not remove it.</p>
</details>
<details name="round-2">
<summary><kbd>C</kbd>&nbsp; Speak the first clause while the model is still writing</summary>
<p><picture><img src="./assets/win.svg" alt="Level cleared" /></picture></p>
<p>First audio in under 500 ms. <a href="https://github.com/AnsFahad/Aura-Live-Streaming-Voice-Agent#how-sentence-boundary-buffering-sbb-achieves-500ms-latency">See how it works</a>.</p>
</details>
</details>

<details>
<summary><picture><source media="(max-width: 640px)" srcset="./assets/round-3-sm.svg" /><img src="./assets/round-3.svg" width="92%" alt="Round 3: video arrives at 30 FPS and the smart model is slow. Your move?" /></picture></summary>
<br />
<details name="round-3">
<summary><kbd>A</kbd>&nbsp; Run fast rules on every frame and send only candidates to the smart model</summary>
<p><picture><img src="./assets/win.svg" alt="Level cleared" /></picture></p>
<p>30 FPS on a 4 GB laptop GPU, because the frame loop never waits for the model. <a href="https://github.com/AnsFahad/QWERTY-Autonomous-Vision-Framework#the-per-frame-loop">See the loop</a>.</p>
</details>
<details name="round-3">
<summary><kbd>B</kbd>&nbsp; Send every frame to the smart model</summary>
<p><picture><img src="./assets/miss.svg" alt="Try another" /></picture></p>
<p>That is 1,800 calls a minute. Too slow, and too expensive.</p>
</details>
<details name="round-3">
<summary><kbd>C</kbd>&nbsp; Look at one frame per second</summary>
<p><picture><img src="./assets/miss.svg" alt="Try another" /></picture></p>
<p>Cheap, but a crash can be over between two frames.</p>
</details>
</details>

<details>
<summary><picture><source media="(max-width: 640px)" srcset="./assets/round-4-sm.svg" /><img src="./assets/round-4.svg" width="92%" alt="Round 4: the robot policy outputs jerky, unsafe paths. Your move?" /></picture></summary>
<br />
<details name="round-4">
<summary><kbd>A</kbd>&nbsp; Train it for longer</summary>
<p><picture><img src="./assets/miss.svg" alt="Try another" /></picture></p>
<p>It may help, but it guarantees nothing. A robot needs a hard limit.</p>
</details>
<details name="round-4">
<summary><kbd>B</kbd>&nbsp; Check every path before it reaches the motors</summary>
<p><picture><img src="./assets/win.svg" alt="Level cleared" /></picture></p>
<p>The filter checks jerk, workspace bounds and grasp stability. Violations fell from 100% to 0% in a CPU test with a small fallback policy. <a href="https://github.com/AnsFahad/AutoQuest#2-verified-cpu-benchmark--telemetry">See the test</a>.</p>
</details>
<details name="round-4">
<summary><kbd>C</kbd>&nbsp; Slow the arm down</summary>
<p><picture><img src="./assets/miss.svg" alt="Try another" /></picture></p>
<p>It would still follow an unsafe path, only later.</p>
</details>
</details>

<p align="center"><a href="https://www.linkedin.com/in/abu-fahad-ansari-2a3a91278/"><picture><source media="(max-width: 640px)" srcset="./assets/experience-sm.svg" /><img src="./assets/experience.svg" width="100%" alt="Experience at AVEVA, Amazon ML Summer School and SDC NITW, with honors and current focus" /></picture></a></p>

<p align="center"><a href="https://github.com/AnsFahad?tab=repositories"><picture><source media="(max-width: 640px)" srcset="./assets/stack-sm.svg" /><img src="./assets/stack.svg" width="100%" alt="Tech stack: languages, AI and vision, backend, data and infrastructure" /></picture></a></p>

<p align="center"><a href="mailto:abufahad.sts@gmail.com?subject=2027%20SWE%20%2F%20AI-ML%20role"><picture><source media="(max-width: 640px)" srcset="./assets/footer-sm.svg" /><img src="./assets/footer.svg" width="100%" alt="Next level: 2027 SWE or AI/ML role. Email me." /></picture></a></p>
