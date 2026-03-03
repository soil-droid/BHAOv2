FROM public.ecr.aws/lambda/python:3.11

# Install requirements into a /package folder
COPY requirements.txt .
RUN pip install -r requirements.txt -t /package

# Copy your application code
COPY src /package/src
COPY data /package/data
COPY lambda_handler.py /package/

WORKDIR /package
CMD ["bash"]
