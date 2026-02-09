# Contributing to AI Workflow System

Thank you for considering contributing to the AI Workflow System! This document provides guidelines for contributing to the project.

## How to Contribute

### Reporting Issues

- **Check existing issues** first to avoid duplicates
- **Use issue templates** when available
- **Provide context**: n8n version, workflow setup, error messages
- **Include workflow export** (sanitize sensitive data first)

### Suggesting Features

Feature requests are welcome! Please:

1. Search existing feature requests
2. Describe the use case clearly
3. Explain why this would be valuable
4. Consider implementation complexity

### Submitting Workflows

We love community-contributed workflow examples!

#### Requirements

- **Working workflow**: Test thoroughly before submitting
- **Documentation**: Include detailed README
- **Sanitized**: Remove all credentials and personal data
- **Reusable**: Use n8n credentials system, not hardcoded keys

#### Workflow Submission Checklist

- [ ] Workflow tested and working
- [ ] README.md with setup instructions
- [ ] All credentials removed from workflow JSON
- [ ] Example screenshots included
- [ ] Use case clearly explained
- [ ] Prerequisites listed
- [ ] Estimated cost per execution documented

### Pull  Requests

#### Before You Start

1. **Discuss major changes** in an issue first
2. **Fork the repository**
3. **Create a feature branch**: `git checkout -b feature/your-feature-name`

#### Pull Request Guidelines

- **Clear description**: What does this PR do and why?
- **Reference issues**: Link related issues
- **Documentation**: Update docs for new features
- **Testing**: Ensure your changes work
- **Commits**: Use clear, descriptive commit messages

#### PR Title Format

```
[Type] Brief description

Types:
- Feature: New functionality
- Fix: Bug fix
- Docs: Documentation changes
- Refactor: Code cleanup
- Example: New workflow example
```

#### Example

```
[Example] LinkedIn automation with sentiment analysis

- Adds sentiment filtering before posting
- Includes toxicity check
- Updates README with configuration
```

## Code Style

### Workflow JSON

- Use descriptive node names
- Add comments via sticky notes for complex logic
- Organize nodes visually for readability
- Remove test data and credentials

### Documentation

- Use Markdown for all docs
- Include code examples with syntax highlighting
- Add screenshots for visual workflows
- Link to official documentation when applicable

### Scripts

- Add comments for complex logic
- Include usage examples
- Handle errors gracefully
- Support both macOS and Linux

## Project Structure

```
AI-Workflow-System/
├── examples/          # Workflow examples
│   └── [use-case]/
│       ├── AI content engine RAG + n8n.json
│       ├── README.md
│       └── screenshots/
├── docs/              # Documentation
├── templates/         # Reusable components
├── scripts/           # Utility scripts
└── tests/             # Test files
```

### Adding a New Example

1. Create directory under `examples/`
2. Add `AI content engine RAG + n8n.json` (credentials removed)
3. Create comprehensive `README.md`
4. Add screenshots to `screenshots/`
5. Update main `README.md` with link

## Documentation Standards

### README.md Structure

```markdown
# [Use Case Name]

[One paragraph description]

## Overview

[What it does how it works]

## Prerequisites

- [ ] Checklist of requirements

## Setup Guide

### Step 1: [Action]
[Instructions]

### Step 2: [Action]
[Instructions]

## Configuration Options

[Customization details]

## Troubleshooting

[Common issues and solutions]

## Cost Estimation

[Expected costs]

## License

MIT
```

### Code Examples

- Always include working code
- Add comments explaining non-obvious parts
- Show expected output
- Use TypeScript/JavaScript for n8n examples

## Testing

### Before Submitting

- [ ] Workflow executes successfully
- [ ] No credentials in export
- [ ] README instructions are accurate
- [ ] Screenshots are clear and relevant
- [ ] Links work
- [ ] Code examples are tested

### Test Checklist for Workflows

- [ ] Fresh import works without errors
- [ ] All nodes configured correctly
- [ ] Credentials setup documented
- [ ] Edge cases handled
- [ ] Error scenarios tested

## Community Guidelines

### Be Respectful

- Assume positive intent
- Be constructive in feedback
- Help newcomers
- Celebrate contributions

### Communication

- **Issues**: For bugs, features, questions
- **Discussions**: For general topics, ideas
- **Pull Requests**: For code changes

## Recognition

Contributors will be:

- Listed in README acknowledgments
- Credited in commit history
- Mentioned in release notes (for significant contributions)

## Questions?

- **General questions**: Open a discussion
- **Bug reports**: Open an issue
- **Security concerns**: Email security@example.com (if applicable)

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

Thank you for contributing to AI Workflow System! 🚀
