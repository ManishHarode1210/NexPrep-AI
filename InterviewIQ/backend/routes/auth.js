const express = require('express');
const User = require('../models/User');
const admin = require('../config/firebase');
const { upload } = require('../config/cloudinary');

const router = express.Router();

/**
 * Middleware to verify Firebase ID Token
 */
const verifyFirebaseToken = async (req, res, next) => {
  const authHeader = req.headers.authorization;
  if (!authHeader || !authHeader.startsWith('Bearer ')) {
    return res.status(401).json({ error: 'Unauthorized: Missing Firebase token' });
  }

  const idToken = authHeader.split('Bearer ')[1];

  try {
    const decodedToken = await admin.auth().verifyIdToken(idToken);
    req.user = decodedToken;
    next();
  } catch (error) {
    console.error("Firebase Auth Error:", error.message);
    res.status(401).json({ error: 'Unauthorized: Invalid token' });
  }
};

/**
 * @route POST /api/auth/sync
 * @desc Syncs a Firebase user with our MongoDB database. 
 * If they don't exist in Mongo, we create a profile.
 */
router.post('/sync', verifyFirebaseToken, async (req, res) => {
  try {
    const { uid, email, name, picture } = req.user;
    
    // Fallback if MongoDB is not connected
    const mongoose = require('mongoose');
    if (mongoose.connection.readyState !== 1) {
      console.warn("MongoDB not connected. Skipping user sync to DB.");
      return res.json({ message: "User logged in (MongoDB skipped)", user: { firebaseUid: uid, email, name } });
    }

    // Check if user exists
    let user = await User.findOne({ firebaseUid: uid });
    
    if (!user) {
      // First time login -> Create MongoDB profile
      user = new User({
        firebaseUid: uid,
        email: email,
        name: name || email.split('@')[0], // Fallback if no name provided by Google
        profilePictureUrl: picture || ""
      });
      await user.save();
    }

    res.json({ message: "User synced successfully", user });
  } catch (err) {
    console.error("Sync Error:", err.message);
    res.status(500).send('Server error during user sync');
  }
});

/**
 * @route POST /api/auth/profile
 * @desc Updates the user profile (target role, experience, profile picture)
 */
router.post('/profile', verifyFirebaseToken, upload.single('profilePicture'), async (req, res) => {
    try {
        const { targetRole, experienceLevel } = req.body;
        const uid = req.user.uid;

        let user = await User.findOne({ firebaseUid: uid });
        if (!user) {
            return res.status(404).json({ error: "User not found in MongoDB" });
        }

        if (targetRole) user.targetRole = targetRole;
        if (experienceLevel) user.experienceLevel = experienceLevel;
        if (req.file) user.profilePictureUrl = req.file.path;

        await user.save();
        res.json({ message: "Profile updated successfully", user });
    } catch (err) {
        console.error("Profile Update Error:", err.message);
        res.status(500).send('Server error');
    }
});

module.exports = router;
