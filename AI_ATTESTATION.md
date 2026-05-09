# AI Use in This Project

Here is a quick breakdown of how I used AI tools while building this face detection system. 

## My Approach
I used AI mostly like an advanced search engine or autocomplete to speed things up, but I made all the actual coding and design choices myself.

### Where I Used AI
- **Getting started fast**: I asked the AI to write the basic Docker and `docker-compose.yml` files, and set up the empty FastAPI folders.
- **Looking up code syntax**: I used it to quickly find how to decode videos with `PyAV` and how to draw boxes using `Pillow`. It is much faster than digging through documentation.
- **Writing tests**: I had it write some basic boilerplate for my `pytest` tests.
- **Basic CSS**: I told it how I wanted the app to look (dark mode, specific layout), and it generated the CSS classes for me.

### What I Did Myself
- **The overall plan**: I decided to use a 3-part setup with React, FastAPI, and PostgreSQL, and figured out how the video upload and live webcam features would connect.
- **Choosing the right tools**: I picked **ONNX Runtime** and the UltraFace model. The AI actually suggested using `mediapipe` at first, but I noticed it secretly relies on OpenCV. Since the rules said "no OpenCV", I ignored the AI's advice and built it with ONNX instead.
- **The hard math parts**: I wrote the custom Non-Maximum Suppression (NMS) code using NumPy to filter the overlapping boxes from the AI model.
- **APIs and Database**: I designed all the routes, WebSockets, and database tables myself.


