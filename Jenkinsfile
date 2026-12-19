pipeline {
    agent any

    stages {
        stage('Checkout Code') {
            steps {
                echo 'Downloading project from GitHub'
                checkout scm
            }
        }

        stage('Build Docker Image') {
            steps {
                echo 'Building Employee Leave Management System'
                bat 'docker build -t employee-leave-system:jenkins-%BUILD_NUMBER% .'
            }
        }

        stage('Build Successful') {
            steps {
                echo 'Docker image built successfully!'
            }
        }
    }
}