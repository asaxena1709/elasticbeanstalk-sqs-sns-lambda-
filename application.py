from flask import Flask, request, render_template_string
import boto3
import json
import os
import uuid

application = Flask(__name__)

sqs = boto3.client("sqs")

QUEUE_URL = os.environ["QUEUE_URL"]

HTML = """
<h1>Contact Us</h1>

<h3>Send us your feedback</h3>

<form method="POST" action="/submit">

    Name:<br>
    <input type="text" name="name" required>
    <br><br>

    Email:<br>
    <input type="email" name="email" required>
    <br><br>

    Message:<br>
    <textarea name="message" required></textarea>
    <br><br>

    <button type="submit">Submit Feedback</button>

</form>
"""


@application.route("/")
def home():
    return render_template_string(HTML)


@application.route("/submit", methods=["POST"])
def submit():

    feedback = {
        "feedback_id": str(uuid.uuid4())[:8],
        "name": request.form["name"],
        "email": request.form["email"],
        "message": request.form["message"]
    }

    sqs.send_message(
        QueueUrl=QUEUE_URL,
        MessageBody=json.dumps(feedback)
    )

    return f"""
    <h2>Thank you for your feedback!</h2>
    <p>Feedback ID: {feedback['feedback_id']}</p>
    <a href="/">Go Back</a>
    """


if __name__ == "__main__":
    application.run()
