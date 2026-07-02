from quart import Quart, render_template, request, redirect, url_for, jsonify
import os
import json

app = Quart(__name__)
DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
NOTES_FILE = os.path.join(DATA_DIR, 'notes.json')

os.makedirs(DATA_DIR, exist_ok=True)

if not os.path.exists(NOTES_FILE):
    with open(NOTES_FILE, 'w', encoding='utf-8') as f:
        json.dump([], f)


def read_notes():
    with open(NOTES_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def write_notes(notes):
    with open(NOTES_FILE, 'w', encoding='utf-8') as f:
        json.dump(notes, f, ensure_ascii=False, indent=2)


@app.route('/')
async def home():
    notes = read_notes()
    return await render_template('notes_app.html', notes=notes)


@app.route('/api/notes', methods=['GET', 'POST'])
async def api_notes():
    if request.method == 'GET':
        notes = read_notes()
        return jsonify(notes)

    payload = await request.get_json()
    if not payload:
        return jsonify({'error': 'Invalid JSON payload'}), 400

    title = payload.get('title', '').strip()
    body = payload.get('body', '').strip()
    if not title or not body:
        return jsonify({'error': 'Title and body are required'}), 400

    notes = read_notes()
    existing = next((note for note in notes if note['title'] == title), None)
    note = {
        'title': title,
        'body': body,
        'updated': request.args.get('updated', '')
    }

    if existing:
        existing.update(note)
    else:
        notes.append(note)

    write_notes(notes)
    return jsonify({'status': 'ok', 'note': note})


@app.route('/api/notes/<title>', methods=['GET'])
async def api_note(title):
    notes = read_notes()
    note = next((note for note in notes if note['title'] == title), None)
    if not note:
        return jsonify({'error': 'Note not found'}), 404
    return jsonify(note)


@app.route('/api/graph', methods=['GET'])
async def api_graph():
    notes = read_notes()
    nodes = [{'id': note['title'], 'label': note['title']} for note in notes]
    links = []
    for note in notes:
        body = note.get('body', '')
        targets = [target.strip() for target in body.replace('[[', '\n').replace(']]', '\n').splitlines() if target.strip()]
        for target in targets:
            if any(other['title'] == target for other in notes):
                links.append({'from': note['title'], 'to': target})
    return jsonify({'nodes': nodes, 'links': links})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
