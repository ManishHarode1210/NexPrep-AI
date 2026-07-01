const express = require('express');
const axios = require('axios');
const router = express.Router();
const { GoogleGenerativeAI } = require('@google/generative-ai');

// Load Gemini API Key
const genAI = process.env.GEMINI_API_KEY ? new GoogleGenerativeAI(process.env.GEMINI_API_KEY) : null;
const ML_SERVER_URL = process.env.ML_SERVER_URL || 'http://localhost:8001';

/**
 * @route POST /api/session/score
 * @desc Proxies the answer to the local PyTorch ML Server for scoring
 */
router.post('/session/score', async (req, res) => {
    try {
        const { question, answer } = req.body;
        
        if (!question || !answer) {
            return res.status(400).json({ error: 'Question and answer are required' });
        }

        // Call our local FastAPI ML Server
        const response = await axios.post(`${ML_SERVER_URL}/model/score`, {
            question,
            answer
        });

        res.json(response.data);
    } catch (error) {
        console.error("ML Server Error:", error.message);
        res.status(502).json({ error: 'Failed to communicate with ML Model Server' });
    }
});

/**
 * @route POST /api/session/generate-question
 * @desc Uses Gemini as the knowledge layer to generate a domain/company specific question
 */
router.post('/session/generate-question', async (req, res) => {
    try {
        if (!genAI) {
            return res.status(500).json({ error: 'GEMINI_API_KEY is missing in .env' });
        }

        const { domain, company, difficulty } = req.body;
        const model = genAI.getGenerativeModel({ model: "gemini-1.5-flash" });

        const prompt = `You are an expert technical interviewer at ${company}. Generate one realistic ${difficulty} level interview question for a ${domain} role. Provide ONLY the question, no introductory text.`;

        const result = await model.generateContent(prompt);
        const question = result.response.text().trim();

        res.json({ question });
    } catch (error) {
        console.error("Gemini API Error:", error.message);
        res.status(500).json({ error: 'Failed to generate question from Gemini API' });
    }
});

module.exports = router;
