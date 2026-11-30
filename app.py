from flask import Flask, render_template, request, jsonify
from chess_engine.game import ChessGame


app = Flask(__name__)

game = ChessGame()



@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")

if __name__ == "__main__":
    app.run(debug=True)