const mongoose = require('mongoose');

const QuestionSchema = new mongoose.Schema({
  questionText: { type: String, required: true },
  candidateAnswer: { type: String, default: "" },
  aiScore: { type: Number, default: 0 },
  aiLabel: { type: String, default: "" },
  aiFeedback: { type: String, default: "" },
  timeTakenSeconds: { type: Number, default: 0 }
});

const SessionSchema = new mongoose.Schema({
  userId: { type: mongoose.Schema.Types.ObjectId, ref: 'User', required: true },
  domain: { type: String, required: true },
  company: { type: String, required: true },
  difficulty: { type: String, required: true },
  questions: [QuestionSchema],
  overallScore: { type: Number, default: 0 },
  isCompleted: { type: Boolean, default: false },
  createdAt: { type: Date, default: Date.now }
});

module.exports = mongoose.model('Session', SessionSchema);
