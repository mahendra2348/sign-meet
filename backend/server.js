// import express from 'express';
// import { AccessToken } from 'livekit-server-sdk';
// import cors from 'cors';
// import dotenv from 'dotenv';

// dotenv.config();

// const createToken = async (roomName, participantName) => {
//   const at = new AccessToken(process.env.LK_API_KEY, process.env.LK_API_SECRET, {
//     identity: participantName,
//   });
//   at.addGrant({ roomJoin: true, room: roomName });
//   return await at.toJwt();
// };

// const app = express();
// app.use(cors());

// app.get('/getToken', async (req, res) => {
//   const { room, name } = req.query;
  
//   if (!room || !name) {
//     return res.status(400).send("Error: Missing room or name");
//   }

//   try {
//     const token = await createToken(room, name);
//     res.json({ token });
//   } catch (e) {
//     console.error("Error generating token:", e);
//     res.status(500).send("Internal Server Error");
//   }
// });

// const PORT = 3000;
// app.listen(PORT, () => {
//   console.log(`Server running on http://localhost:${PORT}`);
// });

import express from 'express';
import { AccessToken, RoomServiceClient } from 'livekit-server-sdk';
import cors from 'cors';
import dotenv from 'dotenv';

dotenv.config();

// Initialize the Room Service to talk to your LiveKit Cloud Dashboard
const livekitHost = process.env.LK_API_URL || 'https://sign-meet-3krlzdb1.livekit.cloud';
const roomService = new RoomServiceClient(livekitHost, process.env.LK_API_KEY, process.env.LK_API_SECRET);

const app = express();
app.use(cors());

// ---> NEW ROUTE: Check if a room exists before creating/joining <---
app.get('/checkRoom', async (req, res) => {
  const { room } = req.query;
  
  if (!room) {
    return res.status(400).send("Error: Missing room name");
  }

  try {
    // Ask LiveKit if this specific room is currently active
    const rooms = await roomService.listRooms([room]);
    
    // If the array has items, the room exists!
    const roomExists = rooms.length > 0;
    
    res.json({ exists: roomExists });
  } catch (e) {
    console.error("Error checking room:", e);
    res.status(500).send("Internal Server Error");
  }
});

// ---> ORIGINAL ROUTE: Generate Token <---
const createToken = async (roomName, participantName) => {
  const at = new AccessToken(process.env.LK_API_KEY, process.env.LK_API_SECRET, {
    identity: participantName,
  });
  at.addGrant({ roomJoin: true, room: roomName });
  return await at.toJwt();
};

app.get('/getToken', async (req, res) => {
  const { room, name } = req.query;
  
  if (!room || !name) {
    return res.status(400).send("Error: Missing room or name");
  }

  try {
    const token = await createToken(room, name);
    res.json({ token });
  } catch (e) {
    console.error("Error generating token:", e);
    res.status(500).send("Internal Server Error");
  }
});

// This tells the server to use Render's port if it exists, otherwise use 3000
const PORT = process.env.PORT || 3000;

app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});