const mongoose = require('mongoose');

const UserSchema = new mongoose.Schema({
  name: { type: String, required: true },
  email: { type: String, required: true, unique: true },
  firebaseUid: { type: String, required: true, unique: true },
  profilePictureUrl: { type: String, default: "" }, // From Cloudinary
  resumePdfUrl: { type: String, default: "" }, // From Cloudinary
  targetRole: { type: String, default: "Software Engineer" },
  experienceLevel: { 
      type: String, 
      enum: ['Fresher', '1-3 Years', '3-5 Years', 'Senior'],
      default: 'Fresher'
  },
  createdAt: { type: Date, default: Date.now }
});

module.exports = mongoose.model('User', UserSchema);
