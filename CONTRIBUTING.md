# Contributing to Network Security Monitoring and Threat Detection System

Thank you for your interest in contributing! Here's how you can help:

## How to Contribute

1. **Fork the repository**
2. **Create a feature branch**
   ```
   git checkout -b feature/your-feature-name
   ```
3. **Commit your changes**
   ```
   git commit -m "Add some feature"
   ```
4. **Push to the branch**
   ```
   git push origin feature/your-feature-name
   ```
5. **Open a Pull Request**

## Development Setup

### Prerequisites
- Python 3.8+
- Node.js 16+
- PostgreSQL
- Redis

### Backend Setup
```bash
cd backend
python -m venv venv
.\venv\Scripts\activate  # On Windows
pip install -r requirements.txt
```

### Frontend Setup
```bash
cd frontend
npm install
```

## Code Style
- Follow PEP 8 for Python code
- Use ESLint and Prettier for JavaScript/TypeScript
- Write meaningful commit messages
- Update documentation when necessary

## Testing
- Write unit tests for new features
- Ensure all tests pass before submitting a PR
- Update tests when fixing bugs

## Reporting Issues
- Check existing issues before creating a new one
- Provide detailed steps to reproduce the issue
- Include error messages and screenshots if applicable

## Code of Conduct

Be respectful and considerate of others. Harassment and discrimination will not be tolerated.
