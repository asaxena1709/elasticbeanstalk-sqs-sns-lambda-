1. Login to AWS Management Console.
2. Search for SQS.
3. Click Create queue.
4. Select queue type: Standard.
5. Enter queue name: FeedbackQueue.
6. Keep the remaining settings at their defaults.
7. Click Create queue.
8. Open the queue and copy:
   - Queue URL
   - Queue ARN

2. Create an SNS topic
1. Search for Simple Notification Service (SNS).
2. Open Topics.
3. Click Create topic.
4. Select type: Standard.
5. Enter topic name: FeedbackNotification.
6. Click Create topic.
7. Copy the Topic ARN.
Create an email subscription:
1. Open the newly created topic.
2. Click Create subscription.
3. Select protocol: Email.
4. Enter your email address.
5. Click Create subscription.
6. Open your inbox and click Confirm subscription.

3. Create the Lambda function

1. Search for AWS Lambda.
2. Click Create function.
3. Choose Author from scratch.
4. Function name: ProcessFeedback.
5. Runtime: Python 3.12, if available.
6. Architecture: x86_64.
7. Under permissions, select Create a new role with basic Lambda permissions.also add sqs permission
8. Click Create function.
Add Lambda code
Open the Code tab, replace the default code with:



import json
import boto3
import os

sns = boto3.client("sns")

SNS_TOPIC_ARN = os.environ["SNS_TOPIC_ARN"]


def lambda_handler(event, context):

    for record in event["Records"]:

        feedback = json.loads(record["body"])

        name = feedback["name"]
        email = feedback["email"]
        message = feedback["message"]

        notification = f"""
        NEW WEBSITE FEEDBACK

        Name: {name}
        Email: {email}

        Message:
        {message}

        Please review this feedback.
        """


        sns.publish(
            TopicArn=SNS_TOPIC_ARN,
            Subject="New Website Feedback",
            Message=notification
        )

        print("Feedback notification sent successfully")

    return {
        "statusCode": 200,
        "body": "Feedback processed"
    }
Click Deploy.
Configure Lambda environment variable
Go to Configuration → Environment variables → Edit.

Add:
Key	Value
SNS_TOPIC_ARN	Your SNS Topic ARN

Save.
Configure Lambda IAM permissions
Go to:

IAM → Roles → Open the execution role created for ProcessFeedback.

Attach the AWS-managed policy:

AWSLambdaSQSQueueExecutionRole

Now add an inline policy:

Permissions → Add permissions → Create inline policy → JSON.

Paste this, replacing the ARN:


{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "sns:Publish",
      "Resource": "YOUR_SNS_TOPIC_ARN"
    }
  ]
}
Part D: Connect SQS to Lambda


1. Open Lambda → ProcessFeedback.
2. Go to Function overview.
3. Click Add trigger.
4. Select SQS.
5. Select FeedbackQueue.
6. Batch size: 1.
7. Enable trigger.
8. Click Add.
Now the architecture has an automatic connection:

SQS → Lambda → SNS


Part E: Create the Flask web application
Now we'll create the actual Contact Us website.

You need Python installed on your laptop and a text editor such as VS Code.
Project structure
Create a folder called FeedbackApp.

Inside it, create two files:


FeedbackApp/
│
├── application.py
│
└── requirements.txt

File 1: application.py
Copy the complete code:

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


File 2: requirements.txt



Flask
boto3
gunicorn


Part F: Configure IAM permissions for Elastic Beanstalk

Our Flask application needs permission to send feedback messages to SQS.

Elastic Beanstalk runs our application on an underlying EC2 instance. Therefore, we need to give the EC2 instance an IAM role.
Step 1: Create an IAM role
1. Open IAM.
2. Go to Roles.
3. Click Create role.
4. Trusted entity type: AWS service.
5. Use case: EC2.
6. Click Next.
7. You can leave the initial policies empty.
8. Role name: FeedbackApp-EC2-Role.
9. Create role.


Step 2: Attach SQS permission
Open the newly created role.

Go to Add permissions → Create inline policy → JSON.

Paste:


{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "sqs:SendMessage"
      ],
      "Resource": "YOUR_SQS_QUEUE_ARN"
    }
  ]
}
Replace YOUR_SQS_QUEUE_ARN with the ARN of FeedbackQueue.

Policy name: AllowFeedbackQueueAccess.

Save.
Step 3: Understand the two roles
IAM role	Responsibility
Lambda execution role	Read SQS messages and publish to SNS
EC2 instance profile role	Send feedback to SQS

Remember that Elastic Beanstalk also needs a service role to manage its environment. This is separate from the EC2 instance profile role.


Part G: Deploy using Elastic Beanstalk


Step 1: Prepare your application ZIP
Your folder should contain three files:


FeedbackApp/
│
├── application.py
├── requirements.txt
└── Procfile
Create the third file called Procfile with no file extension.

Contents:


web: gunicorn application:application
This tells Elastic Beanstalk how to start our Flask application.

Now select the three files and create a ZIP file named:

FeedbackApp.zip

Important: The three files must be at the root of the ZIP, not inside another nested FeedbackApp folder.
Step 2: Create Elastic Beanstalk application
1. Search for Elastic Beanstalk.
2. Click Create application.
3. Application name: FeedbackApp.
4. Environment tier: Web server environment.
5. Environment name: FeedbackApp-Environment.
6. Platform: Python.
7. Select a currently supported Python platform branch.
8. Application code: Upload your code.
9. Upload FeedbackApp.zip.
Step 3: Configure environment settings
For this small demonstration, select a Single instance environment, if available.

Under service access:
- Select or create an Elastic Beanstalk service role.
- Set EC2 instance profile to FeedbackApp-EC2-Role.
Under software configuration, add this environment variable:
Key	Value
QUEUE_URL	Your FeedbackQueue URL

Ensure the application and SQS queue are in the same Region.
Step 4: Deploy
Click Create environment.

Wait for Elastic Beanstalk to provision the infrastructure and deploy the application.
Deployment complete
When the environment health becomes Green, open the generated application URL.Part H: Test the complete project
Now let's test the entire architecture.
Test 1: Open your website
Open the Elastic Beanstalk URL.

Enter the following details:
Field	Test data
Name	Akanksha
Email	akanksha@example.com
Message	I need information about DevOps training.

Click Submit Feedback.

Expected response:
Thank you for your feedback!

Your feedback has been submitted successfully.

Test 2: Check SQS
Go to:

SQS → FeedbackQueue → Send and receive messages.

You can check the queue metrics and message count.

Because Lambda is already connected, it might consume the message immediately.

For a classroom demonstration, you can temporarily disable the Lambda trigger, submit another feedback message, and then inspect the message in SQS. Re-enable the trigger afterward.
Test 3: Check Lambda
Go to:

Lambda → ProcessFeedback → Monitor → View CloudWatch logs.

Open the latest log stream.

You should see:
Feedback notification sent success


Test 4: Check SNS
Open your email inbox.

You should receive:
New Website Feedback


NEW WEBSITE FEEDBACK

Name: Akanksha

Email: akanksha@example.com

Message:

I need information about DevOps training.

Please review this feedback.