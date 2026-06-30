import os
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from backend.app.utils.logger import logger

# Content data representing key knowledge sources
BOOKS_CONTENT = {
    "ai_ml": {
        "Machine_Learning_Tom_Mitchell.pdf": {
            "title": "Machine Learning",
            "author": "Tom Mitchell",
            "chapters": {
                "Chapter_1_Introduction": (
                    "Machine learning is the study of computer algorithms that improve automatically through experience. "
                    "A computer program is said to learn from experience E with respect to some class of tasks T and performance measure P, "
                    "if its performance at tasks in T, as measured by P, improves with experience E. "
                    "For example, a checkers learning program might learn from experience gained by playing games against itself. "
                    "The task T is playing checkers, the performance measure P is the percent of games won, and the training experience E "
                    "is playing practice games against itself."
                ),
                "Chapter_2_Concept_Learning": (
                    "Concept learning is acquiring the definition of a general category given a sample of positive and negative training examples. "
                    "It involves searching through a predefined space of hypotheses to find the hypothesis that best fits the training examples. "
                    "The Find-S algorithm finds the most specific hypothesis consistent with the positive training examples. "
                    "The Candidate Elimination algorithm computes the version space, which is the set of all hypotheses consistent with the training data. "
                    "It maintains a general boundary G (most general hypotheses) and a specific boundary S (most specific hypotheses)."
                ),
                "Chapter_3_Decision_Tree_Learning": (
                    "Decision tree learning is a method for approximating discrete-valued target functions. "
                    "The ID3 algorithm uses entropy and information gain to construct a decision tree. "
                    "Entropy measures the impurity of a collection of examples: Entropy(S) = -p_+ log2(p_+) - p_- log2(p_-). "
                    "Information Gain is the expected reduction in entropy caused by partitioning the examples according to an attribute: "
                    "Gain(S, A) = Entropy(S) - Sum(|S_v|/|S| * Entropy(S_v)). "
                    "To prevent overfitting, trees can be pruned using techniques like reduced error pruning or rule post-pruning."
                ),
                "Chapter_4_Artificial_Neural_Networks": (
                    "Artificial Neural Networks (ANNs) provide a robust approach to approximating real-valued, vector-valued, and discrete-valued target functions. "
                    "The Perceptron is the building block, computing a linear combination of its inputs and applying a threshold. "
                    "Multi-layer networks trained using Backpropagation can learn highly non-linear decision boundaries. "
                    "The backpropagation algorithm uses gradient descent to minimize the squared error between the network outputs and target values, "
                    "updating weights in the direction of the negative gradient."
                ),
                "Chapter_6_Bayesian_Learning": (
                    "Bayesian reasoning provides a probabilistic approach to inference. "
                    "Bayes theorem states that the posterior probability P(h|D) = (P(D|h) * P(h)) / P(D), where P(h) is the prior probability of hypothesis h, "
                    "and P(D|h) is the likelihood of observing data D given h. "
                    "Maximum A Posteriori (MAP) hypothesis chooses the hypothesis with the highest posterior probability. "
                    "Naive Bayes classifier assumes that attribute values are conditionally independent given the target value: "
                    "v_NB = argmax P(v_j) * Product(P(a_i | v_j))."
                )
            }
        },
        "The_Hundred_Page_Machine_Learning_Book_Andriy_Burkov.pdf": {
            "title": "The Hundred-Page Machine Learning Book",
            "author": "Andriy Burkov",
            "chapters": {
                "Chapter_3_Fundamental_Algorithms": (
                    "Linear regression models the relationship between a dependent variable and one or more independent variables. "
                    "Logistic regression uses the sigmoid function 1 / (1 + e^-z) to map real-valued outputs to probabilities between 0 and 1, "
                    "making it suitable for binary classification. "
                    "Support Vector Machines (SVM) find the optimal hyperplane that maximizes the margin between two classes. "
                    "The margin is the distance between the hyperplane and the closest training points, called support vectors. "
                    "The kernel trick allows SVMs to perform non-linear classification by mapping data into higher-dimensional spaces."
                ),
                "Chapter_4_Anatomy_of_a_Learning_Algorithm": (
                    "Every machine learning algorithm consists of three parts: a loss function, an optimization method, and a model representation. "
                    "Gradient descent is an iterative optimization algorithm used to minimize the loss function. "
                    "It takes steps proportional to the negative gradient of the function at the current point. "
                    "Stochastic Gradient Descent (SGD) updates weights using a single random training sample at each step, "
                    "speeding up computation on massive datasets compared to batch gradient descent."
                ),
                "Chapter_5_Basic_Practice": (
                    "In practice, datasets must be split into training, validation, and test sets. "
                    "Overfitting occurs when a model learns the noise in the training data rather than the general pattern, "
                    "leading to low training error but high test error. "
                    "Regularization techniques like L1 (Lasso) and L2 (Ridge) add a penalty term to the loss function to prevent overfitting. "
                    "L1 regularization adds the absolute sum of weights, encouraging sparsity, while L2 adds the squared sum of weights."
                )
            }
        },
        "Machine_Learning_for_Absolute_Beginners.pdf": {
            "title": "Machine Learning for Absolute Beginners",
            "author": "Oliver Theobald",
            "chapters": {
                "Chapter_1_Introduction": (
                    "Machine learning is the process of training computers to learn from data without being explicitly programmed. "
                    "Supervised learning trains on labeled data (where answers are provided), such as predicting house prices or spam detection. "
                    "Unsupervised learning deals with unlabeled data, searching for hidden patterns or groupings (clustering), "
                    "such as customer segmentation. Reinforcement learning trains agents to make decisions by rewarding good actions and punishing bad ones."
                ),
                "Chapter_2_Data_Scrubbing": (
                    "Before feeding data into a machine learning model, it must be scrubbed and preprocessed. "
                    "This involves handling missing values (imputation, deleting rows), encoding categorical variables "
                    "(one-hot encoding, label encoding), and scaling features (standardization, normalization). "
                    "Standardization scales data to have a mean of 0 and standard deviation of 1. Normalization scales data between 0 and 1."
                )
            }
        }
    },
    "data_science": {
        "Introduction_to_ML_with_Python.pdf": {
            "title": "Introduction to Machine Learning with Python",
            "author": "Andreas C. Müller & Sarah Guido",
            "chapters": {
                "Chapter_2_Supervised_Learning_Algorithms": (
                    "Supervised machine learning algorithms are among the most commonly used in data science. "
                    "k-Nearest Neighbors (k-NN) makes predictions by finding the closest training points. "
                    "Linear models like linear regression, Ridge, Lasso, and Logistic Regression are robust baseline models. "
                    "Decision trees are easily interpretable but prone to overfitting. "
                    "Ensemble methods like Random Forests build multiple decision trees and average their predictions to improve generalizability."
                ),
                "Chapter_3_Unsupervised_Learning_and_Preprocessing": (
                    "Preprocessing data is essential for model performance. Principal Component Analysis (PCA) is a technique for dimensionality reduction. "
                    "It finds the directions of maximum variance in high-dimensional data and projects the data onto a lower-dimensional space. "
                    "Clustering algorithms like k-Means partition data into k clusters, minimizing the variance within each cluster. "
                    "DBSCAN is a density-based clustering algorithm that can identify clusters of arbitrary shape and detect noise points."
                )
            }
        },
        "Master_Machine_Learning_Algorithms.pdf": {
            "title": "Master Machine Learning Algorithms",
            "author": "Jason Brownlee",
            "chapters": {
                "Chapter_1_Linear_Algorithms": (
                    "Linear algorithms are simple and fast to train. "
                    "Linear Regression assumes a linear relationship between input features and output. "
                    "Logistic Regression models the probability of a binary class using the logistic function. "
                    "Linear Discriminant Analysis (LDA) is a classification method that projects features onto a lower-dimensional space, "
                    "maximizing the distance between class means while minimizing variance within classes."
                ),
                "Chapter_2_Nonlinear_Algorithms": (
                    "Nonlinear algorithms are more flexible and can capture complex relationships in data. "
                    "Naive Bayes uses Bayes theorem and assumes features are independent, which works surprisingly well for text classification. "
                    "Classification and Regression Trees (CART) construct binary trees. "
                    "Support Vector Machines (SVM) use kernels to draw non-linear boundaries. "
                    "K-Nearest Neighbors (KNN) stores all training cases and classifies new instances based on a distance metric."
                )
            }
        }
    },
    "backend": {
        "Designing_Data_Intensive_Applications.pdf": {
            "title": "Designing Data-Intensive Applications",
            "author": "Martin Kleppmann",
            "chapters": {
                "Chapter_3_Storage_and_Retrieval": (
                    "Storage engines utilize different data structures. Log-Structured Merge-Trees (LSM-Trees) append data "
                    "sequentially to write-ahead logs and write sorted tables (SSTables) to disk, optimizing write performance. "
                    "Compaction runs in the background to merge SSTables. "
                    "B-Trees partition the database into fixed-size blocks (usually 4KB) and organize them hierarchically, "
                    "optimizing read performance and random lookups."
                ),
                "Chapter_7_Transactions": (
                    "Transactions group database operations to guarantee ACID properties: Atomicity, Consistency, Isolation, and Durability. "
                    "Isolation levels prevent concurrency anomalies. "
                    "Read Committed prevents dirty reads and dirty writes. "
                    "Repeatable Read (often implemented via Snapshot Isolation) prevents non-repeatable reads (read skew). "
                    "Serializable isolation guarantees that concurrent execution yields the same result as running transactions sequentially. "
                    "It can be implemented using Two-Phase Locking (2PL) or Serializable Snapshot Isolation (SSI)."
                ),
                "Chapter_5_Replication": (
                    "Replication keeps copies of the same data on multiple nodes connected via network. "
                    "Single-leader replication routes all writes to a leader node, which replicates changes to followers. "
                    "It is simple but introduces a single point of failure. "
                    "Multi-leader replication allows writes to multiple leaders, requiring conflict resolution. "
                    "Leaderless replication (Dynamo-style) allows writes and reads to be sent to any node, "
                    "relying on quorums (W + R > N) to guarantee consistency."
                )
            }
        },
        "Clean_Architecture.pdf": {
            "title": "Clean Architecture",
            "author": "Robert C. Martin",
            "chapters": {
                "Chapter_1_Design_Principles": (
                    "The SOLID design principles guide software organization. "
                    "Single Responsibility Principle (SRP) states a module should have one, and only one, reason to change. "
                    "Open-Closed Principle (OCP) states software artifacts should be open for extension but closed for modification. "
                    "Liskov Substitution Principle (LSP) requires subclasses to be substitutable for their superclasses. "
                    "Interface Segregation Principle (ISP) advises against forcing clients to depend on interfaces they do not use. "
                    "Dependency Inversion Principle (DIP) dictates that high-level policies should not depend on low-level details."
                ),
                "Chapter_2_Component_Cohesion": (
                    "Component cohesion principles dictate how classes are grouped. "
                    "Reuse-Release Equivalence Principle (REP) states the granule of reuse is the granule of release. "
                    "Common Closure Principle (CCP) groups classes that change together for the same reasons. "
                    "Common Reuse Principle (CRP) avoids grouping classes that aren't reused together, preventing unnecessary dependencies."
                )
            }
        }
    },
    "full_stack": {
        "Full_Stack_Web_Development.pdf": {
            "title": "Full Stack Web Development Patterns",
            "author": "Architectural Designs",
            "chapters": {
                "Chapter_1_Web_Protocols": (
                    "HTTP (Hypertext Transfer Protocol) is the foundation of data exchange on the Web. "
                    "REST (Representational State Transfer) is an architectural style utilizing standard HTTP methods: "
                    "GET (retrieve resource), POST (create resource), PUT (update entire resource), PATCH (partial update), and DELETE. "
                    "WebSockets provide bidirectional, full-duplex communication over a single TCP connection, ideal for real-time applications."
                ),
                "Chapter_2_Frontend_State_Management": (
                    "State management is crucial for single-page applications. "
                    "React uses component-level state (useState) and context (useContext) for local state distribution. "
                    "Global state libraries like Redux or Zustand manage application state in a centralized store. "
                    "Server state libraries like React Query handle caching, synchronizing, and updating server state in the UI, "
                    "reducing boilerplate and improving performance."
                )
            }
        }
    }
}

def generate_mock_textbooks(kb_dir: str):
    """
    Scans the knowledge base directory. If role folders are empty,
    generates PDF documents representing core reference textbooks using ReportLab.
    """
    os.makedirs(kb_dir, exist_ok=True)
    
    for role_name, books in BOOKS_CONTENT.items():
        role_path = os.path.join(kb_dir, role_name)
        os.makedirs(role_path, exist_ok=True)
        
        # Check if the folder already contains PDF books
        existing_pdfs = [f for f in os.listdir(role_path) if f.endswith('.pdf')]
        if existing_pdfs:
            logger.info(f"Knowledge base folder for '{role_name}' already contains books. Skipping generation.")
            continue
            
        logger.info(f"Generating mock books in {role_path} using ReportLab...")
        for filename, book_info in books.items():
            filepath = os.path.join(role_path, filename)
            try:
                # Create a PDF using ReportLab
                c = canvas.Canvas(filepath, pagesize=letter)
                
                # Title Page
                c.setFont("Helvetica-Bold", 24)
                c.setFillColorRGB(0.1, 0.3, 0.6)
                c.drawString(72, 600, f"Book: {book_info['title']}")
                c.setFont("Helvetica", 16)
                c.setFillColorRGB(0.3, 0.3, 0.3)
                c.drawString(72, 560, f"Author: {book_info['author']}")
                c.setFont("Helvetica-Oblique", 12)
                c.setFillColorRGB(0.5, 0.5, 0.5)
                c.drawString(72, 520, "Reference Textbook for Candidate Technical Interviews")
                c.showPage()
                
                # Chapters
                for chapter_title, chapter_text in book_info["chapters"].items():
                    c.setFont("Helvetica-Bold", 16)
                    c.setFillColorRGB(0.1, 0.3, 0.6)
                    c.drawString(72, 720, chapter_title.replace("_", " "))
                    
                    c.setFont("Helvetica", 8)
                    c.setFillColorRGB(0.6, 0.6, 0.6)
                    c.drawString(72, 750, f"{book_info['title']} - {book_info['author']}")
                    
                    # Split chapter text into lines to avoid overflow
                    words = chapter_text.split()
                    lines = []
                    current_line = []
                    for word in words:
                        current_line.append(word)
                        if len(" ".join(current_line)) > 80:
                            lines.append(" ".join(current_line[:-1]))
                            current_line = [word]
                    if current_line:
                        lines.append(" ".join(current_line))
                        
                    y = 680
                    c.setFont("Helvetica", 11)
                    c.setFillColorRGB(0.1, 0.1, 0.1)
                    for line in lines:
                        c.drawString(72, y, line)
                        y -= 20
                        if y < 60:
                            c.showPage()
                            c.setFont("Helvetica", 8)
                            c.setFillColorRGB(0.6, 0.6, 0.6)
                            c.drawString(72, 750, f"{book_info['title']} - {book_info['author']}")
                            c.setFont("Helvetica", 11)
                            c.setFillColorRGB(0.1, 0.1, 0.1)
                            y = 700
                    c.showPage()
                    
                c.save()
                logger.info(f"Successfully generated PDF book: {filepath}")
            except Exception as e:
                logger.error(f"Error creating PDF book {filename} via ReportLab: {str(e)}")
