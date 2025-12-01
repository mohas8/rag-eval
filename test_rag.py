import json
import time
from datetime import datetime
from ollama_llm import run_rag_query, query_ollama, get_available_models
from query_database import load_database
from config import PREFERRED_MODEL, FALLBACK_MODELS


class RAGTester:
    """Class to test and evaluate RAG system performance with mixed-language support."""

    def __init__(self, db=None, judge_model=None):
        """Initialize RAG tester."""
        self.db = db or load_database()
        self.test_results = []
        # Use provided judge model or fall back to PREFERRED_MODEL from config
        self.judge_model = judge_model or PREFERRED_MODEL
        print(f"⚖️  Judge Model: {self.judge_model}")

    def evaluate_answer_similarity(self, expected, actual, judge_model=None):
        """
        Use LLM to judge if two answers are equivalent in meaning.
        Enhanced to handle mixed-language evaluation.

        Args:
            expected: Expected answer (English or Bangla)
            actual: Actual RAG system answer
            judge_model: Model to use for evaluation

        Returns:
            Tuple of (is_equivalent: bool, confidence: str, explanation: str)
        """
        # Use instance's judge_model if not explicitly provided
        if judge_model is None:
            judge_model = self.judge_model
        
        judge_prompt = f"""
You are an expert evaluator for a multilingual RAG system. Compare these two answers and determine if they convey the same core information and meaning.

Expected Answer: "{expected}"

Actual Answer: "{actual}"

Evaluation Criteria:
- Do both answers address the same key concepts?
- Is the factual information consistent?
- Minor differences in wording are acceptable
- Focus on semantic equivalence, not exact word matching
- Both answers may be in different languages (English/Bangla) but should convey same meaning
- Consider cross-language consistency where applicable

Respond with ONLY this format:
EQUIVALENT: [TRUE/FALSE]
CONFIDENCE: [HIGH/MEDIUM/LOW]
EXPLANATION: [Brief explanation of your judgment]
"""

        try:
            response = query_ollama(
                judge_prompt, model=judge_model, max_tokens=200, temperature=0.1
            )

            if not response:
                return False, "LOW", "Failed to get evaluation from judge model"

            # Parse response
            lines = response.strip().split("\n")
            equivalent = False
            confidence = "LOW"
            explanation = "Could not parse evaluation"

            for line in lines:
                if line.startswith("EQUIVALENT:"):
                    equivalent = "TRUE" in line.upper()
                elif line.startswith("CONFIDENCE:"):
                    confidence = line.split(":", 1)[1].strip()
                elif line.startswith("EXPLANATION:"):
                    explanation = line.split(":", 1)[1].strip()

            return equivalent, confidence, explanation

        except Exception as e:
            return False, "LOW", f"Error in evaluation: {e}"

    def test_single_question(
        self, question, expected_answer, test_id=None, language="auto"
    ):
        """
        Test a single question and evaluate the result.
        Enhanced with language detection and mixed-language support.

        Args:
            question: Question to ask
            expected_answer: Expected answer for comparison
            test_id: Optional test identifier
            language: Language of the question (auto, english, bangla)

        Returns:
            Dictionary with test results
        """
        print(f"\n🧪 Testing ({language}): {question}")

        start_time = time.time()

        # Get RAG response
        rag_result = run_rag_query(question, db=self.db, k=3)

        end_time = time.time()
        response_time = end_time - start_time

        if not rag_result["success"]:
            return {
                "test_id": test_id,
                "question": question,
                "expected_answer": expected_answer,
                "actual_answer": rag_result["answer"],
                "success": False,
                "equivalent": False,
                "confidence": "N/A",
                "explanation": "RAG query failed",
                "response_time": response_time,
                "sources_found": 0,
                "model_used": None,
                "language": language,
            }

        # Evaluate answer quality
        equivalent, confidence, explanation = self.evaluate_answer_similarity(
            expected_answer, rag_result["answer"]
        )

        result = {
            "test_id": test_id,
            "question": question,
            "expected_answer": expected_answer,
            "actual_answer": rag_result["answer"],
            "success": rag_result["success"],
            "equivalent": equivalent,
            "confidence": confidence,
            "explanation": explanation,
            "response_time": response_time,
            "sources_found": rag_result.get("num_sources", 0),
            "model_used": rag_result.get("model_used"),
            "source_pages": [s["page"] for s in rag_result.get("sources", [])],
            "language": language,
        }

        # Print results
        status = "✅ PASS" if equivalent else "❌ FAIL"
        print(f"{status} - Equivalent: {equivalent} (Confidence: {confidence})")
        print(f"Response time: {response_time:.2f}s")
        print(
            f"Sources: {result['sources_found']} chunks from pages {result['source_pages']}"
        )

        return result

    def run_test_suite(self):
        """Run comprehensive test suite with various question types in English and Bangla."""

        test_cases = [
    # === ENGLISH ALGORITHM QUESTIONS ===
    {
        "id": "algo_en_001",
        "question": "Explain the difference between worst-case and average-case time complexity for an algorithm.",
        "expected": "Worst-case time is the maximum running time over all inputs of a given size, while average-case is the expected running time over a probability distribution on inputs.",
        "language": "english",
    },
    {
        "id": "algo_en_002",
        "question": "Use the Master theorem to find the asymptotic solution of T(n) = 2T(n/2) + n.",
        "expected": "Here a=2, b=2, f(n)=n and n^(log_b a)=n, so it matches Master theorem case 2 and T(n) = Θ(n log n).",
        "language": "english",
    },
    {
        "id": "algo_en_003",
        "question": "Use the Master theorem to solve the recurrence T(n) = 3T(n/2) + n.",
        "expected": "a=3, b=2 so n^(log_b a) = n^log₂3 ≈ n^1.585; since f(n)=n = O(n^(log₂3−ε)), this is case 1 and T(n) = Θ(n^log₂3).",
        "language": "english",
    },
    {
        "id": "algo_en_004",
        "question": "What is the main difference between merge sort and quicksort in terms of partitioning and merging?",
        "expected": "Merge sort does expensive merging but simple splitting, while quicksort does expensive partitioning but trivial combining of already partitioned subarrays.",
        "language": "english",
    },
    {
        "id": "algo_en_005",
        "question": "Why is heapsort considered an in-place algorithm while mergesort usually is not?",
        "expected": "Heapsort stores the heap within the array and uses only O(1) extra space, whereas mergesort typically needs an auxiliary array of size Θ(n) for merging.",
        "language": "english",
    },
    {
        "id": "algo_en_006",
        "question": "Define a stable sorting algorithm and give an example where stability matters.",
        "expected": "A stable sort preserves the relative order of equal keys; it matters when sorting records on one key after previously sorting them on another key to maintain secondary ordering.",
        "language": "english",
    },
    {
        "id": "algo_en_007",
        "question": "What is a hash function and what properties should a good hash function have?",
        "expected": "A hash function maps keys to table indices; a good one spreads keys uniformly, minimizes collisions, and is efficient to compute.",
        "language": "english",
    },
    {
        "id": "algo_en_008",
        "question": "Compare separate chaining and open addressing for resolving hash collisions.",
        "expected": "Chaining stores colliding keys in linked lists or buckets per slot, allowing load factor above 1, while open addressing stores all keys in the array and probes alternative slots, which is more cache-friendly but sensitive to clustering.",
        "language": "english",
    },
    {
        "id": "algo_en_009",
        "question": "What is the load factor of a hash table and how does it affect performance?",
        "expected": "The load factor α is n/m, the ratio of stored keys to table slots; keeping α bounded ensures expected constant-time insert and search in typical hash table designs.",
        "language": "english",
    },
    {
        "id": "algo_en_010",
        "question": "List the defining properties of a red-black tree.",
        "expected": "Nodes are red or black, the root is black, all leaves are black NILs, red nodes have black children, and every path from a node to descendant leaves has the same number of black nodes.",
        "language": "english",
    },
    {
        "id": "algo_en_011",
        "question": "Why do red-black trees guarantee O(log n) height?",
        "expected": "The coloring and black-height properties ensure that no path is more than twice as long as any other, so the height is O(log n) for n nodes.",
        "language": "english",
    },
    {
        "id": "algo_en_012",
        "question": "Explain how union by rank and path compression optimize the disjoint-set union–find structure.",
        "expected": "Union by rank attaches the shorter tree under the taller one and path compression flattens trees during find, together giving almost constant amortized time O(α(n)) per operation.",
        "language": "english",
    },
    {
        "id": "algo_en_013",
        "question": "Why does BFS correctly compute shortest paths in an unweighted graph?",
        "expected": "BFS explores vertices in order of increasing distance from the source by levels, so the first time a vertex is discovered, its distance is the length of a shortest path in edges.",
        "language": "english",
    },
    {
        "id": "algo_en_014",
        "question": "What assumption about edge weights is required for Dijkstra’s algorithm to be correct?",
        "expected": "All edge weights must be nonnegative; otherwise a shorter path involving a negative edge might be found after a vertex is already finalized.",
        "language": "english",
    },
    {
        "id": "algo_en_015",
        "question": "How does Bellman–Ford detect a negative-weight cycle reachable from the source?",
        "expected": "After |V|−1 relaxations of all edges, it performs one more pass; if any distance still decreases, there is a reachable negative-weight cycle.",
        "language": "english",
    },
    {
        "id": "algo_en_016",
        "question": "Explain the idea of dynamic programming in contrast to plain recursion.",
        "expected": "Dynamic programming uses optimal substructure and overlapping subproblems, storing and reusing solutions in a table instead of recomputing them via naive recursion.",
        "language": "english",
    },
    {
        "id": "algo_en_017",
        "question": "Write the recurrence for the rod-cutting problem with prices p[i].",
        "expected": "Let r[n] be maximum revenue; then r[n] = max_{1≤i≤n} (p[i] + r[n−i]) with base case r[0] = 0.",
        "language": "english",
    },
    {
        "id": "algo_en_018",
        "question": "Define the optimal substructure property and give an example.",
        "expected": "Optimal substructure means an optimal solution contains optimal solutions to subproblems, such as shortest paths in a graph or the rod-cutting problem.",
        "language": "english",
    },
    {
        "id": "algo_en_019",
        "question": "What is the greedy-choice property and how does it relate to correctness of greedy algorithms?",
        "expected": "The greedy-choice property says a globally optimal solution can be built by repeatedly making a locally optimal choice; proving this property helps show a greedy algorithm is correct.",
        "language": "english",
    },
    {
        "id": "algo_en_020",
        "question": "Describe how Huffman coding constructs an optimal prefix code.",
        "expected": "It repeatedly merges the two least-frequent symbols into a new node, building a binary tree whose root-to-leaf paths define a prefix code with minimum weighted path length.",
        "language": "english",
    },
    {
        "id": "algo_en_021",
        "question": "What is a loop invariant and how is it used to prove the correctness of an algorithm like insertion sort?",
        "expected": "A loop invariant is a property that holds before and after each iteration; for insertion sort it states that the prefix before the current index is sorted, and proving initialization, maintenance, and termination yields correctness.",
        "language": "english",
    },
    {
        "id": "algo_en_022",
        "question": "Compare adjacency lists and adjacency matrices for graph representation in terms of space and neighbor iteration.",
        "expected": "Adjacency lists use Θ(V+E) space and allow efficient iteration over neighbors, while adjacency matrices use Θ(V²) space but support O(1) edge existence queries.",
        "language": "english",
    },
    {
        "id": "algo_en_023",
        "question": "How is depth-first search used to obtain a topological ordering of a DAG?",
        "expected": "Run DFS and order vertices in reverse order of finishing times; this produces a valid topological ordering for a directed acyclic graph.",
        "language": "english",
    },
    {
        "id": "algo_en_024",
        "question": "What is linear search and how does it work?",
        "expected": "Linear search checks each element in a list sequentially until the target is found or the list ends.",
        "language": "english",
    },
    {
        "id": "algo_en_025",
        "question": "State the cut property used in minimum spanning tree algorithms.",
        "expected": "For any cut that respects the MST, the lightest edge crossing the cut is in some minimum spanning tree.",
        "language": "english",
    },
    {
        "id": "algo_en_026",
        "question": "Briefly compare Prim’s and Kruskal’s algorithms for constructing an MST.",
        "expected": "Prim’s algorithm grows a single tree using a priority queue of edges from the tree, while Kruskal’s sorts edges and adds the next lightest safe edge using a disjoint-set structure; both run in O(E log V) with appropriate data structures.",
        "language": "english",
    },
    {
        "id": "algo_en_027",
        "question": "What is a residual network in the context of max-flow algorithms?",
        "expected": "The residual network contains edges that represent remaining capacity to send more flow or undo existing flow along each original edge.",
        "language": "english",
    },
    {
        "id": "algo_en_028",
        "question": "Explain how the Edmonds–Karp algorithm improves the Ford–Fulkerson method.",
        "expected": "Edmonds–Karp always chooses the shortest augmenting path in terms of edges via BFS, ensuring a polynomial-time bound of O(VE²) for max flow.",
        "language": "english",
    },
    {
        "id": "algo_en_029",
        "question": "What is the main idea behind the Knuth–Morris–Pratt string matching algorithm?",
        "expected": "KMP precomputes a prefix function for the pattern and uses it to avoid rechecking characters in the text, achieving Θ(n+m) time for text length n and pattern length m.",
        "language": "english",
    },
    {
        "id": "algo_en_030",
        "question": "What is a spurious hit in the Rabin–Karp algorithm and how is it handled?",
        "expected": "A spurious hit is when hash values match but the substrings differ; the algorithm verifies equality by directly comparing the characters when hashes match.",
        "language": "english",
    },
    {
        "id": "algo_en_031",
        "question": "What is bubble sort?",
        "expected": "Bubble sort is a simple sorting algorithm that repeatedly swaps adjacent elements if they are in the wrong order.",
        "language": "english",
    },
    {
        "id": "algo_en_032",
        "question": "What is amortized analysis and why is it useful?",
        "expected": "Amortized analysis bounds the average cost per operation over a sequence, showing that although some operations may be expensive, the average cost remains small, as in dynamic array resizing.",
        "language": "english",
    },
    {
        "id": "algo_en_033",
        "question": "How does randomization help quicksort achieve good expected performance on any fixed input?",
        "expected": "Randomly choosing pivots removes dependence on input order, making highly unbalanced partitions unlikely and ensuring expected Θ(n log n) time for any fixed input.",
        "language": "english",
    },
    {
        "id": "algo_en_034",
        "question": "What are the time complexities of insert, extract-min, and decrease-key in a binary min-heap?",
        "expected": "Insert and decrease-key both take O(log n) in a binary heap, and extract-min also takes O(log n) time.",
        "language": "english",
    },
    {
        "id": "algo_en_035",
        "question": "Describe the main idea of the linear-time selection algorithm (median-of-medians).",
        "expected": "It groups elements into small groups, finds medians of groups, recursively selects the median of the medians as a pivot, partitions around it, and recurses on the relevant side, giving worst-case Θ(n) time.",
        "language": "english",
    },
    {
        "id": "algo_en_036",
        "question": "What is the difference between a binary search tree and a balanced binary search tree such as an AVL tree?",
        "expected": "A plain BST does not enforce height balance and may become skewed, while an AVL tree maintains a height-balance condition after updates to guarantee O(log n) height.",
        "language": "english",
    },
    {
        "id": "algo_en_037",
        "question": "Why is the decision-tree model used to prove lower bounds for comparison-based sorting?",
        "expected": "Any comparison sort can be represented as a decision tree whose internal nodes are comparisons; the number of leaves must be at least n!, leading to a lower bound of Ω(n log n) comparisons.",
        "language": "english",
    },
    {
        "id": "algo_en_038",
        "question": "What is the main limitation of counting sort compared to comparison-based sorting algorithms?",
        "expected": "Counting sort requires keys to be small integers in a known range 0..k and uses Θ(n+k) space and time, so it is not suitable when the key range is huge or unknown.",
        "language": "english",
    },
    {
        "id": "algo_en_039",
        "question": "How can BFS be used to determine whether an undirected graph is bipartite?",
        "expected": "Color vertices with two colors while running BFS, assigning opposite colors to neighbors; if a conflict is detected where both endpoints of an edge have the same color, the graph is not bipartite.",
        "language": "english",
    },
    {
        "id": "algo_en_040",
        "question": "Explain how topological sorting can be used to solve shortest-path problems on a DAG.",
        "expected": "Compute a topological order and then relax all edges following that order, processing each vertex once, to obtain single-source shortest paths in linear time.",
        "language": "english",
    },

    # === BANGLA ALGORITHM QUESTIONS ===
    {
        "id": "algo_bn_001",
        "question": "অ্যালগরিদমের worst-case এবং average-case টাইম কমপ্লেক্সিটির মধ্যে পার্থক্য কি?",
        "expected": "Worst-case টাইম একটি নির্দিষ্ট সাইজের ইনপুটের জন্য সর্বোচ্চ সময়, আর average-case হল ইনপুটের একটি সম্ভাব্য ডিস্ট্রিবিউশনের ওপর গড় সময়।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_002",
        "question": "Master theorem ব্যবহার করে T(n) = 2T(n/2) + n log n রিকারেন্সটির এসিম্পটোটিক ফর্ম নির্ণয় কর।",
        "expected": "এখানে a=2, b=2, তাই n^(log_b a)=n। f(n)=n log n যা n থেকে log n গুণ বড়, তাই case 2 অনুসারে T(n)=Θ(n log² n)।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_003",
        "question": "Quick sort এবং merge sort এর মধ্যে প্রধান পার্থক্য কি?",
        "expected": "Merge sort-এ ভাগ করা সহজ কিন্তু merge ব্যয়বহুল, আর quick sort-এ partition ব্যয়বহুল কিন্তু পরে শুধু সাবঅ্যারেগুলোকে রিকার্সিভলি sort করতে হয়, merge লাগে না।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_004",
        "question": "অ্যারে কি?",
        "expected": "অ্যারে হল একটি ডেটা স্ট্রাকচার যা একই টাইপের একাধিক উপাদান সংরক্ষণ করে।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_005",
        "question": "Stable sorting অ্যালগরিদম বলতে কি বোঝায়?",
        "expected": "Stable sort সমান key বিশিষ্ট রেকর্ডগুলোর পূর্ববর্তী আপেক্ষিক ক্রম অক্ষুণ্ণ রাখে, যা multi-key sort-এর ক্ষেত্রে গুরুত্বপূর্ণ।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_006",
        "question": "Hash function কি এবং একটি ভাল hash function-এর বৈশিষ্ট্য কি হওয়া উচিত?",
        "expected": "Hash function key-কে টেবিলের সূচকে ম্যাপ করে; ভাল hash function keys গুলোকে প্রায় ইউনিফর্মভাবে ছড়ায়, কম collision তৈরি করে এবং কম্পিউট করতে দ্রুত হয়।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_007",
        "question": "Hash table এ load factor কি এবং performance এর সাথে এর সম্পর্ক কি?",
        "expected": "Load factor α = n/m, যেখানে n হল key এবং m হল slot সংখ্যা। α সীমিত রাখলে chaining বা open addressing উভয় ক্ষেত্রেই expected O(1) টাইমে অপারেশন করা যায়।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_008",
        "question": "Separate chaining এবং open addressing collision resolution পদ্ধতির তুলনা কর।",
        "expected": "Chaining-এ প্রতি slot-এ linked list বা bucket থাকে, আর open addressing-এ সব key একই টেবিলে রাখা হয় এবং collision হলে অন্য slot প্রোব করা হয়; open addressing ক্যাশ ফ্রেন্ডলি হলেও ক্লাস্টারিং-এর ঝুঁকি বেশি।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_009",
        "question": "স্ট্যাক কি?",
        "expected": "স্ট্যাক হল একটি LIFO (Last In First Out) ডেটা স্ট্রাকচার যেখানে শেষে যোগ করা উপাদান প্রথমে বের করা হয়।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_010",
        "question": "Red-black tree কেন height O(log n) গ্যারান্টি দিতে পারে?",
        "expected": "কালার এবং black-height কনস্ট্রেইন্টগুলো পথের দৈর্ঘ্যকে সীমিত রাখে, ফলে সর্বোচ্চ উচ্চতা সর্বনিম্ন উচ্চতার দ্বিগুণের বেশি হয় না এবং মোট উচ্চতা O(log n)।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_011",
        "question": "Union by rank এবং path compression একসাথে ব্যবহার করলে disjoint-set structure এর performance কেমন হয়?",
        "expected": "দুটি হিউরিস্টিক একসাথে ব্যবহার করলে Make-Set, Union এবং Find অপারেশনগুলো প্রায় কনস্ট্যান্ট এমর্টাইজড টাইমে চলে, তাত্ত্বিকভাবে O(α(n))।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_012",
        "question": "BFS কিভাবে আনওয়েটেড গ্রাফে shortest path বের করতে সক্ষম হয়?",
        "expected": "BFS source থেকে লেয়ার ধরে ধরে ভিজিট করে, ফলে প্রথমবার কোনো vertex এ পৌঁছানোই ওই vertex এর জন্য সর্বনিম্ন এজ সংখ্যার পথ।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_013",
        "question": "Dijkstra অ্যালগরিদম কোন শর্তে ভুল রেজাল্ট দিতে পারে?",
        "expected": "গ্রাফে যদি negative-weight edge থাকে, তবে Dijkstra আগে কোনো vertex ফাইনাল করে দেওয়ার পরও পরে আরো ছোট পথ আবিষ্কৃত হতে পারে, ফলে ফলাফল ভুল হয়।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_014",
        "question": "Bellman–Ford অ্যালগরিদমের মূল সুবিধা কি Dijkstra-এর তুলনায়?",
        "expected": "Bellman–Ford negative-weight edge হ্যান্ডল করতে পারে এবং reachable negative-weight cycle detect করতে পারে, যদিও এর টাইম বেশি।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_015",
        "question": "Dynamic programming কি এবং সাধারণ recursion থেকে এর পার্থক্য কি?",
        "expected": "Dynamic programming overlapping subproblem আর optimal substructure ব্যবহার করে সাবপ্রব্লেমের রেজাল্ট টেবিলে সংরক্ষণ করে; স্রেফ recursion একই সাবপ্রব্লেম অনেকবার সমাধান করে।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_016",
        "question": "Rod-cutting সমস্যার জন্য DP রিকারেন্সটি লেখো।",
        "expected": "যদি r[n] হয় দৈর্ঘ্য n এর রডের সর্বোচ্চ আয়, তবে r[n] = max_{1≤i≤n} (p[i] + r[n−i]) এবং r[0] = 0।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_017",
        "question": "Optimal substructure বৈশিষ্ট্যের একটি উদাহরণ দাও।",
        "expected": "Shortest path problem-এ source থেকে কোনো vertex পর্যন্ত সবচেয়ে ছোট পথের যে কোনো সাবপাথও একটি shortest path, অর্থাৎ optimal substructure আছে।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_018",
        "question": "Greedy-choice property বলতে কি বোঝায়?",
        "expected": "এটি বোঝায় যে প্রতিটি ধাপে locally optimal choice নিয়ে গ্লোবাল optimal solution তৈরি করা যায়, যেমন activity selection problem-এ earliest finish time নির্বাচন।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_019",
        "question": "Huffman coding কিভাবে একটি optimal prefix code তৈরি করে?",
        "expected": "প্রতিবার সবচেয়ে কম frequency এর দুইটি নোড merge করে একটি binary tree গঠন করে এবং root থেকে leaf পর্যন্ত পথের দৈর্ঘ্য অনুসারে code অ্যাসাইন করে, যাতে weighted path length মিনি-মাইজ হয়।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_020",
        "question": "Loop invariant কি এবং insertion sort-এর সঠিকতা প্রমাণে এটি কিভাবে কাজে লাগে?",
        "expected": "Loop invariant হল এমন একটি প্রপার্টি যা লুপের প্রতিটি iteration-এর আগে ও পরে সত্য থাকে; insertion sort-এ এটি বলে যে current index-এর আগের অংশ সবসময় sort করা থাকে, যা প্রমাণ করলে অ্যালগরিদম সঠিকতা বোঝা যায়।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_021",
        "question": "Adjacency list এবং adjacency matrix এর space কমপ্লেক্সিটির পার্থক্য কি?",
        "expected": "Adjacency list Θ(V+E) স্পেস নেয়, আর adjacency matrix Θ(V²) স্পেস নেয়, যেখানে V হল vertex এবং E হল edge সংখ্যা।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_022",
        "question": "Directed acyclic graph (DAG) এ topological sort কিভাবে করা হয়?",
        "expected": "DFS চালিয়ে প্রতিটি vertex এর finishing time রেকর্ড করে এবং তারপর finishing time এর decreasing order এ vertexগুলো সাজালে একটি topological order পাওয়া যায়।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_023",
        "question": "DFS ব্যবহার করে directed গ্রাফে cycle detect করা যায় কিভাবে?",
        "expected": "DFS চলাকালীন কোনো vertex থেকে তার ancestor-এ edge পাওয়া গেলে, অর্থাৎ back edge থাকলে, একটি cycle রয়েছে বুঝতে পারা যায়।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_024",
        "question": "Minimum spanning tree-এর cut property টি কী বলে?",
        "expected": "কোনো cut যা কোনো MST কে respect করে, সেই cut-এর সবচেয়ে হালকা edge টি কোনো না কোনো MST-র অংশ হবে।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_025",
        "question": "Prim এবং Kruskal অ্যালগরিদমের মূল পার্থক্যটি কি?",
        "expected": "Prim একটি vertex থেকে শুরু করে ধীরে ধীরে tree বাড়ায়, আর Kruskal সব edge sort করে এবং সর্বনিম্ন ও safe edge গুলো disjoint-set দিয়ে যোগ করে forest থেকে MST তৈরি করে।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_026",
        "question": "Residual network কি এবং max-flow সমস্যায় এটি কেন দরকার?",
        "expected": "Residual network দেখায় কোন edge-এ আরো কত ফ্লো পাঠানো যায় বা কতটা undo করা যায়; Ford–Fulkerson পদ্ধতিতে নতুন augmenting path খুঁজতে এটি ব্যবহার করা হয়।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_027",
        "question": "Edmonds–Karp অ্যালগরিদমে কেন BFS ব্যবহার করা হয়?",
        "expected": "BFS দিয়ে সবসময় সর্বনিম্ন এজ সংখ্যা বিশিষ্ট augmenting path নেওয়া হয়, ফলে augmenting step গুলোর সংখ্যা পলিনোমিয়াল সীমার মধ্যে থাকে এবং মোট কমপ্লেক্সিটি O(VE²)।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_028",
        "question": "KMP স্ট্রিং ম্যাচিং অ্যালগরিদমের মূল ধারণা কি?",
        "expected": "KMP প্যাটার্নের জন্য prefix-function প্রি-কম্পিউট করে এবং mismatch হলে সেই তথ্য ব্যবহার করে প্যাটার্নকে সরায়, ফলে টেক্সটের ক্যারেক্টারগুলো পুনরায় পরীক্ষা করা লাগে না।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_029",
        "question": "Rabin–Karp অ্যালগরিদমে rolling hash কিভাবে কাজ করে?",
        "expected": "প্যাটার্ন দৈর্ঘ্যের প্রতিটি সাবস্ট্রিং-এর hash value দক্ষভাবে আপডেট করা হয়, আগের hash থেকে কেবল একটি ক্যারেক্টার বাদ এবং নতুন একটি যোগ করে নতুন hash হিসাব করা হয়।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_030",
        "question": "Top-down memoization আর bottom-up tabulation এর মধ্যে পার্থক্য কি?",
        "expected": "Top-down এ recursion চালিয়ে প্রয়োজনীয় সাবপ্রব্লেম solve করে cache করা হয়, bottom-up এ ছোট থেকে বড় সব সাবপ্রব্লেম টেবিলে আগে থেকেই ইটারেটিভভাবে solve করা হয়।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_031",
        "question": "Amortized analysis কি এবং dynamic array উদাহরণ দিয়ে বোঝাও।",
        "expected": "Amortized analysis অনেকগুলো অপারেশনের মোট খরচ গড়ে ভাগ করে; dynamic array তে মাঝে মাঝে O(n) রিসাইজ হলেও গড়ে প্রতি ইনসার্ট O(1) এমর্টাইজড টাইমে করা যায়।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_032",
        "question": "Randomized quicksort কেন গড়ে ভাল পারফরম্যান্স দেয়?",
        "expected": "Randomized pivot নেওয়ায় অধিকাংশ ক্ষেত্রেই balanced partition পাওয়া যায়, ফলে expected recursion depth O(log n) এবং মোট টাইম Θ(n log n)।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_033",
        "question": "Binary heap-এ insert, extract-min এবং decrease-key অপারেশনের টাইম কমপ্লেক্সিটি কত?",
        "expected": "Binary heap-এ insert এবং decrease-key উভয়েই O(log n), extract-min ও O(log n) সময় নেয়।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_034",
        "question": "কিউ কি?",
        "expected": "কিউ হল একটি FIFO (First In First Out) ডেটা স্ট্রাকচার যেখানে প্রথমে যোগ করা উপাদান প্রথমে বের করা হয়।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_035",
        "question": "Comparison-based sorting অ্যালগরিদমের জন্য decision-tree lower bound কি?",
        "expected": "কোনো comparison sort n! টি permutation আলাদা করতে অন্তত log₂(n!) = Θ(n log n) টি comparison লাগবে, তাই lower bound Ω(n log n)।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_036",
        "question": "Counting sort এর একটি সীমাবদ্ধতা কি?",
        "expected": "Key গুলোকে অবশ্যই সীমিত integer range-এ থাকতে হয় এবং k অনেক বড় হলে Θ(n+k) স্পেস ও টাইম অকার্যকর হয়ে যায়।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_037",
        "question": "BFS ব্যবহার করে কিভাবে কোনো undirected গ্রাফ bipartite কিনা তা যাচাই করা যায়?",
        "expected": "BFS চালিয়ে দুই রঙে vertex গুলোকে রঙ করা হয়, প্রতিটি edge-এর দুই প্রান্ত ভিন্ন রঙ হলে bipartite; একই রঙ পেলে গ্রাফ bipartite নয়।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_038",
        "question": "লিংকড লিস্ট কি?",
        "expected": "লিংকড লিস্ট হল একটি ডেটা স্ট্রাকচার যেখানে প্রতিটি নোড ডেটা এবং পরবর্তী নোডের পয়েন্টার ধারণ করে।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_039",
        "question": "Binary counter increment করার amortized cost কেন O(1)?",
        "expected": "প্রতিটি বিট খুব কম বার flip হয়; m বার increment করলে মোট flip O(m), তাই প্রতি অপারেশনের গড় খরচ O(1)।",
        "language": "bangla",
    },
    {
        "id": "algo_bn_040",
        "question": "Greedy অ্যালগরিদম কোন ধরনের সমস্যার ক্ষেত্রে সাধারণত ভাল কাজ করে?",
        "expected": "যেসব সমস্যায় greedy-choice property এবং optimal substructure বিদ্যমান, যেমন interval scheduling বা Huffman coding, সেখানে greedy অ্যালগরিদম সাধারণত optimal solution দেয়।",
        "language": "bangla",
    },

    # === MIXED LANGUAGE TEXTBOOK QUESTIONS ===
    {
        "id": "textbook_mix_001",
        "question": "According to the textbook, why is the worst-case running time of merge sort Θ(n log n)?",
        "expected": "The recurrence T(n)=2T(n/2)+Θ(n) arises from splitting and linear-time merging; solving it by the Master theorem gives Θ(n log n) in the worst case.",
        "language": "english",
    },
    {
        "id": "textbook_mix_002",
        "question": "বই অনুযায়ী randomized quicksort-এর expected রানিং টাইম কিভাবে বিশ্লেষণ করা হয়?",
        "expected": "টেক্সটবুকে pivot র্যান্ডম হওয়ার কারণে partition গড়ে balanced হয় ধরে প্রত্যাশিত recursion tree height O(log n) ধরে Θ(n log n) expected টাইম বের করা হয়।",
        "language": "bangla",
    },
    {
        "id": "textbook_mix_003",
        "question": "Explain how the textbook uses loop invariants to prove the correctness of insertion sort.",
        "expected": "It defines the invariant that the subarray A[1..j−1] is sorted before each iteration, shows it holds initially, is preserved by inserting A[j] into position, and implies full correctness at termination.",
        "language": "english",
    },
    {
        "id": "textbook_mix_004",
        "question": "বাবল সর্ট কিভাবে কাজ করে?",
        "expected": "বাবল সর্ট পাশাপাশি উপাদানগুলোকে তুলনা করে ক্রমানুসারে সাজিয়ে দেয়।",
        "language": "bangla",
    },
    {
        "id": "textbook_mix_005",
        "question": "How does the textbook derive the Θ(n log n) lower bound for comparison-based sorting using decision trees?",
        "expected": "It models any comparison sort as a decision tree with at least n! leaves and shows the height is at least log₂(n!) = Θ(n log n), giving the lower bound on comparisons.",
        "language": "english",
    },
    {
        "id": "textbook_mix_006",
        "question": "টেক্সটবুকে matrix-chain multiplication-এর জন্য DP রিকারেন্স কি ভাবে লেখা হয়েছে?",
        "expected": "বইয়ে m[i,j] = min_{i≤k<j}(m[i,k] + m[k+1,j] + p_{i−1}p_kp_j) রিকারেন্সটি ব্যবহৃত হয়, যেখানে p গুলো ম্যাট্রিক্স ডাইমেনশন নির্দেশ করে।",
        "language": "bangla",
    },
    {
        "id": "textbook_mix_007",
        "question": "According to the textbook, what is the role of the prefix function in the KMP algorithm?",
        "expected": "The prefix function encodes the length of the longest proper prefix that is also a suffix for each prefix of the pattern, guiding how far to shift the pattern after a mismatch.",
        "language": "english",
    },
    {
        "id": "textbook_mix_008",
        "question": "বই অনুযায়ী Rabin–Karp অ্যালগরিদমে expected running time Θ(n + m) কেন ধরা হয়?",
        "expected": "ধরা হয় যে হ্যাশ ফাংশন ইউনিফর্ম, তাই স্পুরিয়াস হিটের প্রত্যাশিত সংখ্যা সীমিত থাকে এবং প্রতিটি ম্যাচ কনফার্ম করার খরচসহ মোট সময় Θ(n + m)।",
        "language": "bangla",
    },
    {
        "id": "textbook_mix_009",
        "question": "How does the textbook define and use potential functions in amortized analysis of dynamic arrays?",
        "expected": "It defines potential proportional to the unused capacity of the array and shows that the amortized cost of insertion, including occasional resizing, is bounded by a constant.",
        "language": "english",
    },
    {
        "id": "textbook_mix_010",
        "question": "লিনিয়ার সার্চ কি?",
        "expected": "লিনিয়ার সার্চ হল একটি অনুসন্ধান অ্যালগরিদম যা তালিঙ5ার প্রতিটি উপাদান একে একে যাচাই করে।",
        "language": "bangla",
    },
    {
        "id": "textbook_mix_011",
        "question": "According to the textbook, what is the dynamic programming formulation of the longest common subsequence problem?",
        "expected": "It defines c[i,j] as the LCS length of prefixes X[1..i] and Y[1..j] with recurrence c[i,j]=c[i−1,j−1]+1 if characters match, else c[i,j]=max(c[i−1,j],c[i,j−1]).",
        "language": "english",
    },
    {
        "id": "textbook_mix_012",
        "question": "টেক্সটবুকে LCS টেবিল থেকে কিভাবে actual subsequence রিকনস্ট্রাক্ট করার প্রক্রিয়া দেখানো হয়েছে?",
        "expected": "ডান-নিচ কোণ থেকে শুরু করে যদি diagonal move হয় তবে সেই ক্যারেক্টার LCS-এ থাকে, নইলে বড় মানের দিকে (উপর বা বামে) move করে শেষে উল্টো করে subsequence তৈরি করা হয়।",
        "language": "bangla",
    },
    {
        "id": "textbook_mix_013",
        "question": "Explain the textbook’s algorithm for computing strongly connected components using DFS.",
        "expected": "Run DFS to compute finishing times, form the transpose graph, then run DFS in order of decreasing finishing times; each tree in the second pass is one strongly connected component.",
        "language": "english",
    },
    {
        "id": "textbook_mix_014",
        "question": "বইয়ে Floyd–Warshall অ্যালগরিদমে intermediate vertex-এর ধারণাটি কিভাবে ব্যবহার করা হয়েছে?",
        "expected": "প্রতিটি ধাপে k নম্বর vertex কে intermediate হিসেবে allow করে d[i,j,k] স্টেট আপডেট করা হয়, যেখানে d[i,j,k] হচ্ছে ১..k পর্যন্ত intermediate ব্যবহার করে i থেকে j পর্যন্ত সর্বনিম্ন দূরত্ব।",
        "language": "bangla",
    },
    {
        "id": "textbook_mix_015",
        "question": "According to the textbook, what are the main steps in Johnson’s algorithm for all-pairs shortest paths?",
        "expected": "Run Bellman–Ford from a new source to compute potentials, reweight edges to remove negative weights, then run Dijkstra from each vertex on the reweighted graph and adjust distances back.",
        "language": "english",
    },
    {
        "id": "textbook_mix_016",
        "question": "টেক্সটবুকে activity selection সমস্যার জন্য greedy algorithm এর সঠিকতা কিভাবে প্রমাণ করা হয়েছে?",
        "expected": "বইয়ে দেখানো হয়েছে যে earliest finish time অনুযায়ী নির্বাচিত activity কোনো optimal solution-এর অংশ এবং এর পরে অবশিষ্ট সাবপ্রব্লেমও একই ধরনের থাকে, ফলে greedy-choice property এবং optimal substructure দুটোই পূরণ হয়।",
        "language": "bangla",
    },
    {
        "id": "textbook_mix_017",
        "question": "How does the textbook justify the use of disjoint-set data structures in Kruskal’s algorithm?",
        "expected": "It shows that efficient union and find operations are needed to test whether an edge connects different components and that union-by-rank with path compression makes Kruskal’s run in almost linear time plus sorting.",
        "language": "english",
    },
    {
        "id": "textbook_mix_018",
        "question": "বইতে বর্ণিত B-tree এর ডিগ্রি এবং height এর সম্পর্ক কি ভাবে বিশ্লেষণ করা হয়েছে?",
        "expected": "বইয়ে দেখানো হয়েছে যে প্রতিটি internal node এ কমপক্ষে t সন্তান থাকায় প্রায় প্রতি লেভেলে t গুণ করে node সংখ্যা বাড়ে এবং মোট key সংখ্যা n হলে height O(log_t n) হয়।",
        "language": "bangla",
    },
    {
        "id": "textbook_mix_019",
        "question": "According to the textbook, why is counting sort stable and how is it implemented to ensure stability?",
        "expected": "Counting sort processes the input array from right to left when placing elements into the output array based on cumulative counts, preserving the relative order of equal keys.",
        "language": "english",
    },
    {
        "id": "textbook_mix_020",
        "question": "টেক্সটবুকে radix sort এর correctness কিভাবে ব্যাখ্যা করা হয়েছে, বিশেষ করে least significant digit approach-এর জন্য?",
        "expected": "বইয়ে দেখানো হয়েছে যে যদি প্রতিটি digit sort stable হয়, তবে কম significant digit থেকে বেশি significant digit পর্যন্ত ক্রমান্বয়ে sort করলে শেষ পর্যন্ত পুরো key টিই sort হয়ে যায়।",
        "language": "bangla",
    },
    {
        "id": "textbook_mix_021",
        "question": "How does the textbook use decision trees to argue that randomized comparison sorts still obey the Ω(n log n) lower bound?",
        "expected": "It notes that randomization chooses among deterministic decision trees, but each such tree must still have height Ω(n log n), so the expected number of comparisons is Ω(n log n).",
        "language": "english",
    },
    {
        "id": "textbook_mix_022",
        "question": "বইয়ে Bellman–Ford অ্যালগরিদমের প্রমাণে relaxation এর ধারণা কিভাবে ব্যবহার করা হয়েছে?",
        "expected": "প্রতিটি edge relax করে distance estimate update করার মাধ্যমে দেখানো হয় যে |V|−১ বার relaxation এর পরে source থেকে reachable shortest path গুলো সঠিক distance estimate পায়।",
        "language": "bangla",
    },
    {
        "id": "textbook_mix_023",
        "question": "According to the textbook, what is the main idea behind amortized analysis of stack operations with occasional multipop?",
        "expected": "It charges enough amortized cost to each push so that the total charged cost covers all pops, showing that sequences of pushes and multipops still have O(1) amortized time per operation.",
        "language": "english",
    },
    {
        "id": "textbook_mix_024",
        "question": "টেক্সটবুক অনুযায়ী dynamic table (array) shrinking করলে কীভাবে thrashing এড়ানো যায়?",
        "expected": "বইয়ে পরামর্শ দেওয়া হয় যে টেবিল ছোট করার সময় লোড ফ্যাক্টর যথেষ্ট কম হলে তবেই রিসাইজ করা উচিত, যেমন size অর্ধেকে নামানোর সময় বেশ কিছু মার্জিন রাখা, যাতে বারবার grow–shrink হওয়া এড়ানো যায়।",
        "language": "bangla",
    },
    {
        "id": "textbook_mix_025",
        "question": "How does the textbook formally define NP-completeness?",
        "expected": "A problem is NP-complete if it is in NP and every problem in NP can be polynomially reduced to it.",
        "language": "english",
    },
    {
        "id": "textbook_mix_026",
        "question": "বইতে 3-SAT থেকে CLIQUE সমস্যায় reduction-এর মূল ধারণাটি কি?",
        "expected": "প্রতিটি clause থেকে একটি করে vertex-এর সেট তৈরি করে এবং compatible literal গুলোর মধ্যে edge দিয়ে এমন গ্রাফ বানানো হয় যাতে size-k clique থাকলে সেটা একটি satisfiable assignment এর সাথে মিলে যায়।",
        "language": "bangla",
    },
    {
        "id": "textbook_mix_027",
        "question": "What is a stack data structure?",
        "expected": "A stack is a LIFO (Last In First Out) data structure where elements are added and removed from the top.",
        "language": "english",
    },
    {
        "id": "textbook_mix_028",
        "question": "সর্টিং অ্যালগরিদম কি?",
        "expected": "সর্টিং অ্যালগরিদম হল একটি পদ্ধতি যা উপাদানগুলোকে ক্রমানুসারে সাজায়।",
        "language": "bangla",
    },
    {
        "id": "textbook_mix_029",
        "question": "What does the textbook highlight as the main weakness of backtracking for NP-complete problems?",
        "expected": "Backtracking explores a potentially exponential search tree and, without strong pruning, cannot avoid exponential running time on worst-case inputs.",
        "language": "english",
    },
    {
        "id": "textbook_mix_030",
        "question": "রিকারশন কি?",
        "expected": "রিকারশন হল একটি পদ্ধতি যেখানে একটি ফাংশন নিজেই নিজেকে কল করে।",
        "language": "bangla",
    },
    {
        "id": "textbook_mix_031",
        "question": "According to the textbook, what is the key difference between Las Vegas and Monte Carlo randomized algorithms?",
        "expected": "Las Vegas algorithms always return a correct answer but with random running time, whereas Monte Carlo algorithms have bounded running time but may occasionally return an incorrect answer.",
        "language": "english",
    },
    {
        "id": "textbook_mix_032",
        "question": "বাইনারি সার্চ কি?",
        "expected": "বাইনারি সার্চ হল একটি অনুসন্ধান অ্যালগরিদম যা সাজানো তালিঙ5ায় দ্রুত অনুসন্ধান করে।",
        "language": "bangla",
    },
    {
        "id": "textbook_mix_033",
        "question": "How does the textbook justify that universal hashing keeps the expected number of collisions low?",
        "expected": "It defines a universal family of hash functions and proves that for any set of keys, the expected number of collisions over a random choice from the family is small, giving expected constant-time operations.",
        "language": "english",
    },
    {
        "id": "textbook_mix_034",
        "question": "টেক্সটবুক অনুযায়ী skip list-এর expected height এবং search টাইম কেমন হয়?",
        "expected": "লেভেলগুলো coin flip দিয়ে নির্ধারণ করায় expected height O(log n) এবং search, insert, delete সবই expected O(log n) সময়ে চলে।",
        "language": "bangla",
    },
    {
        "id": "textbook_mix_035",
        "question": "According to the textbook, why do Fibonacci heaps improve the theoretical running time of Dijkstra’s algorithm?",
        "expected": "Because insert and decrease-key are amortized O(1) in a Fibonacci heap, Dijkstra’s running time becomes O(E + V log V) instead of O((V+E) log V).",
        "language": "english",
    },
    {
        "id": "textbook_mix_036",
        "question": "বইয়ে potential method ব্যবহার করে dynamic table expansion-এর amortized বিশ্লেষণ কিভাবে করা হয়েছে?",
        "expected": "একটি potential function দিয়ে দেখানো হয়েছে যে expansion এর সময় যে বড় খরচ হয় তা পূর্ববর্তী বহু সস্তা অপারেশনের জমাকৃত potential দিয়ে পরিশোধিত হয়, ফলে প্রতি ইনসার্টের amortized cost O(1)।",
        "language": "bangla",
    },
    {
        "id": "textbook_mix_037",
        "question": "According to the textbook, what is the main idea of linear programming duality?",
        "expected": "Every linear program has an associated dual, and the optimal values of the primal and dual are equal under suitable feasibility conditions, providing bounds and insights for algorithms.",
        "language": "english",
    },
    {
        "id": "textbook_mix_038",
        "question": "ট্রি ডেটা স্ট্রাকচার কি?",
        "expected": "ট্রি হল একটি হায়ারার্কিক্যাল ডেটা স্ট্রাকচার যেখানে নোডগুলো প্যারেন্ট-চাইল্ড সম্পর্ক দ্বারা সংযুক্ত।",
        "language": "bangla",
    },
    {
        "id": "textbook_mix_039",
        "question": "According to the textbook, what is the role of reductions in proving problems NP-complete?",
        "expected": "Reductions transform instances of known NP-complete problems into instances of new problems in polynomial time, showing the new problems are at least as hard as the original ones.",
        "language": "english",
    },
    {
        "id": "textbook_mix_040",
        "question": "টেক্সটবুকে set cover সমস্যার জন্য greedy approximation algorithm এর ধারণাটি কি?",
        "expected": "বইয়ে দেখানো হয়েছে যে প্রতিবার cost-per-uncovered-element সর্বনিম্ন এমন সেট নির্বাচন করলে একটি O(log n)-approximation পাওয়া যায়, যেখানে n হল এলিমেন্ট সংখ্যা।",
        "language": "bangla",
    },

    # === ADVANCED TEXTBOOK CONCEPTS ===
    {
        "id": "advanced_001",
        "question": "Formally define the class P as given in the textbook.",
        "expected": "P is the class of decision problems that can be solved by a deterministic Turing machine in polynomial time in the size of the input.",
        "language": "english",
    },
    {
        "id": "advanced_002",
        "question": "Formal definition অনুযায়ী NP ক্লাসের সমস্যাগুলোকে কিভাবে বর্ণনা করা হয়?",
        "expected": "NP হলো সেই সিদ্ধান্ত সমস্যা যেগুলোর yes-instance-এর জন্য পলিনোমিয়াল সাইজের certificate থাকে যা deterministic Turing machine পলিনোমিয়াল টাইমে verify করতে পারে।",
        "language": "bangla",
    },
    {
        "id": "advanced_003",
        "question": "What is an NP-hard problem according to the textbook?",
        "expected": "A problem is NP-hard if every problem in NP can be polynomially reduced to it, so it is at least as hard as any problem in NP.",
        "language": "english",
    },
    {
        "id": "advanced_004",
        "question": "NP-complete problem বলতে কি বোঝায়?",
        "expected": "যে সমস্যা NP ক্লাসের মধ্যে এবং NP এর প্রত্যেকটি সমস্যা পলিনোমিয়াল টাইমে এতে reduce করা যায়, তাকে NP-complete বলা হয়।",
        "language": "bangla",
    },
    {
        "id": "advanced_005",
        "question": "Explain the concept of polynomial-time many-one reduction.",
        "expected": "It is a function computable in polynomial time that maps instances of one decision problem to another such that yes-instances map to yes-instances and no-instances to no-instances.",
        "language": "english",
    },
    {
        "id": "advanced_006",
        "question": "Cook–Levin theorem অনুযায়ী SAT সমস্যাটি সম্পর্কে কি বলা হয়েছে?",
        "expected": "Cook–Levin theorem প্রমাণ করে যে SAT প্রথম প্রমাণিত NP-complete সমস্যা, অর্থাৎ NP-এর সব সমস্যা পলিনোমিয়াল টাইমে SAT-এ reduce করা যায়।",
        "language": "bangla",
    },
    {
        "id": "advanced_007",
        "question": "What is the significance of the P vs NP question in complexity theory?",
        "expected": "It asks whether every problem whose solutions can be verified quickly can also be solved quickly; resolving P vs NP would determine the limits of efficient computation.",
        "language": "english",
    },
    {
        "id": "advanced_008",
        "question": "গ্রাফ কি?",
        "expected": "গ্রাফ হল একটি ডেটা স্ট্রাকচার যা নোড এবং এজ দিয়ে গঠিত।",
        "language": "bangla",
    },
    {
        "id": "advanced_009",
        "question": "Describe the linear programming formulation for the shortest-path problem in a directed graph with nonnegative weights.",
        "expected": "One can assign a variable d(v) to each vertex and constrain d(t)−d(s) to be minimized subject to d(v)−d(u) ≤ w(u,v) for every edge, capturing all path constraints.",
        "language": "english",
    },
    {
        "id": "advanced_010",
        "question": "বইয়ে network flow সমস্যার জন্য max-flow min-cut theorem কিভাবে স্টেট করা হয়েছে?",
        "expected": "থিওরেমটি বলে যে একটি নেটওয়ার্কে source থেকে sink পর্যন্ত সর্বোচ্চ flow-এর মান সমান কোনো একটি minimum s–t cut-এর capacity-এর সাথে।",
        "language": "bangla",
    },
    {
        "id": "advanced_011",
        "question": "What is the dual of a linear programming problem in standard form, conceptually?",
        "expected": "The dual assigns variables to constraints of the primal and constructs a new linear program whose optimal value equals the primal’s under suitable conditions, providing bounds and complementary slackness conditions.",
        "language": "english",
    },
    {
        "id": "advanced_012",
        "question": "টেক্সটবুক অনুযায়ী approximation algorithm-এর performance ratio বা approximation ratio কিভাবে সংজ্ঞায়িত হয়?",
        "expected": "মিনিমাইজেশন সমস্যায় অ্যালগরিদমের solution value এবং optimal value-এর অনুপাত ALG/OPT এর সর্বোচ্চ মানকে এবং ম্যাক্সিমাইজেশনে OPT/ALG এর সর্বোচ্চ মানকে approximation ratio বলা হয়।",
        "language": "bangla",
    },
    {
        "id": "advanced_013",
        "question": "What is a queue data structure?",
        "expected": "A queue is a FIFO (First In First Out) data structure where elements are added at the rear and removed from the front.",
        "language": "english",
    },
    {
        "id": "advanced_014",
        "question": "সিলেকশন সর্ট কি?",
        "expected": "সিলেকশন সর্ট সবচেয়ে ছোট উপাদান খুঁজে বের করে সামনে রাখে।",
        "language": "bangla",
    },
    {
        "id": "advanced_015",
        "question": "What is randomized rounding in the context of approximation algorithms?",
        "expected": "It solves a linear-program relaxation and then converts fractional solutions to integral ones by treating fractional values as probabilities and rounding randomly, analyzing expected feasibility and cost.",
        "language": "english",
    },
    {
        "id": "advanced_016",
        "question": "ইনসারশন সর্ট কি?",
        "expected": "ইনসারশন সর্ট প্রতিটি উপাদান নিয়ে সঠিক জায়গায় সন্নিবেশ করে।",
        "language": "bangla",
    },
    {
        "id": "advanced_017",
        "question": "Explain the notion of a fully polynomial-time approximation scheme (FPTAS).",
        "expected": "An FPTAS is a family of algorithms that for any instance and ε>0 runs in time polynomial in both input size and 1/ε and returns a (1+ε)-approximate solution.",
        "language": "english",
    },
    {
        "id": "advanced_018",
        "question": "টেক্সটবুক অনুযায়ী 0/1 knapsack সমস্যার জন্য pseudo-polynomial DP অ্যালগরিদম কেন strong NP-completeness ভাঙে না?",
        "expected": "কারণ টাইম কমপ্লেক্সিটি ক্যাপাসিটি W-এর উপর নির্ভর করে, যা ইনপুটের মানে polynomial হলেও বিট-লেংথে এক্সপোনেনশিয়াল হতে পারে, তাই এটি প্রকৃত পলিনোমিয়াল টাইম নয়।",
        "language": "bangla",
    },
    {
        "id": "advanced_019",
        "question": "What is a linked list?",
        "expected": "A linked list is a data structure where each element (node) contains data and a pointer to the next node.",
        "language": "english",
    },
    {
        "id": "advanced_020",
        "question": "হ্যাশ টেবিল কি?",
        "expected": "হ্যাশ টেবিল হল একটি ডেটা স্ট্রাকচার যা দ্রুত ডেটা অ্যাক্সেস দেয়।",
        "language": "bangla",
    },
    {
        "id": "advanced_021",
        "question": "Explain the idea of simulated annealing as a randomized local search technique.",
        "expected": "Simulated annealing sometimes accepts worse moves with a probability that decreases over time, helping escape local optima while gradually focusing the search toward better solutions.",
        "language": "english",
    },
    {
        "id": "advanced_022",
        "question": "বইয়ে randomized algorithm এর জন্য expected polynomial time বলতে কি বোঝানো হয়েছে?",
        "expected": "যে অ্যালগরিদমের রানিং টাইমের গড় মান, তার নিজস্ব random choice-এর উপর expectation নিয়ে, ইনপুট সাইজের পলিনোমিয়াল দ্বারা সীমাবদ্ধ থাকে।",
        "language": "bangla",
    },
    {
        "id": "advanced_023",
        "question": "What are Chernoff bounds and why are they useful in randomized algorithms?",
        "expected": "Chernoff bounds give exponentially decreasing bounds on tail probabilities of sums of independent random variables, helping analyze error probabilities and concentration in randomized algorithms.",
        "language": "english",
    },
    {
        "id": "advanced_024",
        "question": "বইয়ে hashing এর context এ универсাল hashing ব্যবহারের একটি মূল সুবিধা কি?",
        "expected": "Universal hashing ব্যবহার করলে adversarial বা খারাপ key distribution সত্ত্বেও প্রত্যাশিত সংখ্যক collision কম থাকে এবং average-case performance ভাল থাকে।",
        "language": "bangla",
    },
    {
        "id": "advanced_025",
        "question": "Explain the high-level idea of the randomized min-cut algorithm.",
        "expected": "It repeatedly contracts random edges until only two supernodes remain and returns the edges between them as a cut; repeating the process multiple times gives a high probability of finding a minimum cut.",
        "language": "english",
    },
    {
        "id": "advanced_026",
        "question": "বইয়ে skip list কে balanced tree এর probabilistic বিকল্প হিসেবে কিভাবে বর্ণনা করা হয়েছে?",
        "expected": "Skip list লেভেলগুলো coin flip দিয়ে নির্ধারণ করে probabilistically balanced linked list স্ট্রাকচার তৈরি করে, যেটি balanced tree-এর মতোই expected O(log n) সার্চ টাইম দেয়।",
        "language": "bangla",
    },
    {
        "id": "advanced_027",
        "question": "What is an array?",
        "expected": "An array is a data structure that stores a fixed-size collection of elements of the same type in contiguous memory locations.",
        "language": "english",
    },
    {
        "id": "advanced_028",
        "question": "টেক্সটবুক অনুযায়ী splay tree এর amortized কমপ্লেক্সিটি কেমন এবং কেন?",
        "expected": "সকল basic অপারেশনের জন্য amortized টাইম O(log n), কারণ splaying প্রক্রিয়া amortized বিশ্লেষণে previous অপারেশনের উপর distributed হয়ে যায়।",
        "language": "bangla",
    },
    {
        "id": "advanced_029",
        "question": "Explain the main idea behind the push–relabel algorithm for maximum flow.",
        "expected": "It assigns heights to vertices and repeatedly pushes excess flow along admissible edges or relabels vertices to find new admissible edges, converging to a maximum preflow that is then a max flow.",
        "language": "english",
    },
    {
        "id": "advanced_030",
        "question": "বইয়ে push–relabel অ্যালগরিদমের correctness কীভাবে উচ্চস্তরে যুক্তি দেওয়া হয়েছে?",
        "expected": "প্রমাণে দেখানো হয় যে পর্যাপ্ত সময় পরে কোনো admissible edge থাকে না এবং তখন preflow এবং height function এর গুণাগুণের কারণে resulting flow একটি legal max flow হয়।",
        "language": "bangla",
    },
    {
        "id": "advanced_031",
        "question": "What is the role of complementary slackness in linear programming optimality conditions?",
        "expected": "Complementary slackness relates primal and dual solutions; at optimality, each constraint’s slack is zero whenever its corresponding dual variable is positive, providing a certificate of optimality.",
        "language": "english",
    },
    {
        "id": "advanced_032",
        "question": "বইয়ে randomized rounding দ্বারা set cover approximation বিশ্লেষণে expectation এবং Markov/Chernoff bound কিভাবে ব্যবহার করা হয়?",
        "expected": "প্রথমে expected coverage দেখানো হয় এবং তারপর probability bound দিয়ে দেখানো হয় যে constraint গুলো যথেষ্ট উচ্চ probability নিয়ে পূরণ হবে, এবং একই সাথে cost optimal-এর কাছাকাছি থাকবে।",
        "language": "bangla",
    },
    {
        "id": "advanced_033",
        "question": "Explain the difference between Monte Carlo and Las Vegas algorithms in terms of error and running time.",
        "expected": "Monte Carlo algorithms have bounded running time but may err with small probability, while Las Vegas algorithms are always correct but their running time is a random variable.",
        "language": "english",
    },
    {
        "id": "advanced_034",
        "question": "বই অনুসারে random walk ভিত্তিক অ্যালগরিদমের convergence বিশ্লেষণে কোন ধারণা ব্যবহার করা হয়?",
        "expected": "Markov chain এবং তার stationary distribution-এর ধারণা ব্যবহার করে দেখানো হয় কত দ্রুত random walk প্রয়োজনীয় distribution-এ converge করে।",
        "language": "bangla",
    },
    {
        "id": "advanced_035",
        "question": "What is the main idea of using random sampling to speed up deterministic algorithms, as discussed in the textbook?",
        "expected": "Randomly sampling a small subset of elements can provide good estimates or guide deterministic decisions, reducing work while keeping correctness or approximation guarantees with high probability.",
        "language": "english",
    },
    {
        "id": "advanced_036",
        "question": "পয়েন্টার কি?",
        "expected": "পয়েন্টার হল একটি ভেরিয়েবল যা অন্য ভেরিয়েবলের মেমোরি অ্যাড্রেস ধারণ করে।",
        "language": "bangla",
    },
    {
        "id": "advanced_037",
        "question": "What is recursion in programming?",
        "expected": "Recursion is when a function calls itself to solve smaller instances of the same problem.",
        "language": "english",
    },
    {
        "id": "advanced_038",
        "question": "টেক্সটবুক অনুযায়ী গ্রিডি অ্যালগরিদমের সীমাবদ্ধতা কি, বিশেষ করে NP-hard সমস্যার ক্ষেত্রে?",
        "expected": "গ্রিডি অ্যালগরিদম local decision নিয়ে চলে, তাই অনেক NP-hard সমস্যায় এটি খুব খারাপ worst-case approximation দিতে পারে এবং optimal থেকে অনেক দূরে চলে যেতে পারে।",
        "language": "bangla",
    },
    {
        "id": "advanced_039",
        "question": "Explain why strong NP-completeness rules out an FPTAS unless P = NP.",
        "expected": "If a strongly NP-complete problem had an FPTAS, scaling and rounding arguments would yield a true polynomial-time algorithm, implying P=NP, which is considered unlikely.",
        "language": "english",
    },
    {
        "id": "advanced_040",
        "question": "ভেরিয়েবল কি?",
        "expected": "ভেরিয়েবল হল একটি নামযুক্ত মেমোরি লোকেশন যেখানে ডেটা সংরক্ষণ করা হয়।",
        "language": "bangla",
    },

    # === NEGATIVE TEST CASES ===
    {
        "id": "negative_001",
        "question": "How do I bake a chocolate cake in an oven?",
        "expected": "No relevant information found",
        "language": "english",
    },
    {
        "id": "negative_002",
        "question": "আমি কিভাবে বাসায় বিরিয়ানি রান্না করতে পারি?",
        "expected": "কোন প্রাসঙ্গিক তথ্য পাওয়া যায়নি",
        "language": "bangla",
    },
    {
        "id": "negative_003",
        "question": "Give me a detailed workout plan to build muscle in three months.",
        "expected": "No relevant information found",
        "language": "english",
    },
    {
        "id": "negative_004",
        "question": "এক মাসে ইংরেজি স্পিকিং শেখার জন্য কি রুটিন ফলো করব?",
        "expected": "কোন প্রাসঙ্গিক তথ্য পাওয়া যায়নি",
        "language": "bangla",
    },
    {
        "id": "negative_005",
        "question": "What is the current stock price of Apple today?",
        "expected": "No relevant information found",
        "language": "english",
    },
    {
        "id": "negative_006",
        "question": "আজ ঢাকার আবহাওয়া কেমন এবং বৃষ্টি হবে কি?",
        "expected": "কোন প্রাসঙ্গিক তথ্য পাওয়া যায়নি",
        "language": "bangla",
    },
    {
        "id": "negative_007",
        "question": "Recommend some tourist attractions and restaurants in Paris for a 5-day trip.",
        "expected": "No relevant information found",
        "language": "english",
    },
    {
        "id": "negative_008",
        "question": "কক্সবাজার ঘুরতে গেলে ভালো হোটেল আর রেস্টুরেন্ট সাজেস্ট করো।",
        "expected": "কোন প্রাসঙ্গিক তথ্য পাওয়া যায়নি",
        "language": "bangla",
    },
    {
        "id": "negative_009",
        "question": "Explain the rules of football and strategies for winning matches.",
        "expected": "No relevant information found",
        "language": "english",
    },
    {
        "id": "negative_010",
        "question": "ক্রিকেটে ভালো ওপেনিং ব্যাটসম্যান হওয়ার জন্য কি প্রশিক্ষণ নেয়া উচিত?",
        "expected": "কোন প্রাসঙ্গিক তথ্য পাওয়া যায়নি",
        "language": "bangla",
    },
    {
        "id": "negative_011",
        "question": "How do I become a professional photographer with a DSLR camera?",
        "expected": "No relevant information found",
        "language": "english",
    },
    {
        "id": "negative_012",
        "question": "আমি কিভাবে অনলাইন মার্কেটিং শিখে ব্যবসা শুরু করব?",
        "expected": "কোন প্রাসঙ্গিক তথ্য পাওয়া যায়নি",
        "language": "bangla",
    },
    {
        "id": "negative_013",
        "question": "What is merge sort?",
        "expected": "Merge sort is a divide-and-conquer sorting algorithm that divides the array into halves, sorts them, and merges them back.",
        "language": "english",
    },
    {
        "id": "negative_014",
        "question": "মার্জ সর্ট কি?",
        "expected": "মার্জ সর্ট হল একটি সর্টিং অ্যালগরিদম যা তালিঙ5াকে ভাগ করে সাজিয়ে একত্রিত করে।",
        "language": "bangla",
    },
    {
        "id": "negative_015",
        "question": "What is quick sort?",
        "expected": "Quick sort is a sorting algorithm that selects a pivot element and partitions the array around it.",
        "language": "english",
    },
    {
        "id": "negative_016",
        "question": "বাংলাদেশের সাম্প্রতিক রাজনৈতিক খবরগুলো কি?",
        "expected": "কোন প্রাসঙ্গিক তথ্য পাওয়া যায়নি",
        "language": "bangla",
    },
    {
        "id": "negative_017",
        "question": "What is a heap?",
        "expected": "A heap is a tree-based data structure that satisfies the heap property where parent nodes have higher or lower values than children.",
        "language": "english",
    },
    {
        "id": "negative_018",
        "question": "আমি কিভাবে নিজে নিজে গিটার রিপেয়ার করতে শিখব?",
        "expected": "কোন প্রাসঙ্গিক তথ্য পাওয়া যায়নি",
        "language": "bangla",
    },
    {
        "id": "negative_019",
        "question": "What is depth-first search?",
        "expected": "Depth-first search is a graph traversal algorithm that explores as far as possible along each branch before backtracking.",
        "language": "english",
    },
    {
        "id": "negative_020",
        "question": "লুপ কি?",
        "expected": "লুপ হল একটি প্রোগ্রামিং কন্সট্রাক্ট যা কোড বারবার এক্সিকিউট করে।",
        "language": "bangla",
    },
    {
        "id": "negative_021",
        "question": "What is a loop in programming?",
        "expected": "A loop is a control structure that repeats a block of code multiple times until a condition is met.",
        "language": "english",
    },
    {
        "id": "negative_022",
        "question": "If-else statement কি?",
        "expected": "If-else statement হল একটি কন্ডিশনাল স্ট্যাটমেন্ট যা শর্ত অনুযায়ী কোড এক্সিকিউট করে।",
        "language": "bangla",
    },
    {
        "id": "negative_023",
        "question": "What is a function in programming?",
        "expected": "A function is a reusable block of code that performs a specific task and can be called multiple times.",
        "language": "english",
    },
    {
        "id": "negative_024",
        "question": "BFS কি?",
        "expected": "BFS বা Breadth-First Search হল একটি গ্রাফ ট্রাভার্সাল অ্যালগরিদম যা স্তর অনুসারে ট্রাভার্স করে।",
        "language": "bangla",
    },
    {
        "id": "negative_025",
        "question": "What is a parameter in a function?",
        "expected": "A parameter is a variable in a function definition that accepts values passed when the function is called.",
        "language": "english",
    },
    {
        "id": "negative_026",
        "question": "Return statement কি?",
        "expected": "Return statement একটি ফাংশন থেকে মান ফেরত পাঠায়।",
        "language": "bangla",
    },
    {
        "id": "negative_027",
        "question": "What is a string data type?",
        "expected": "A string is a data type that represents text as a sequence of characters.",
        "language": "english",
    },
    {
        "id": "negative_028",
        "question": "Integer data type কি?",
        "expected": "Integer data type হল একটি ডেটা টাইপ যা পূর্ণ সংখ্যা সংরক্ষণ করে।",
        "language": "bangla",
    },
    {
        "id": "negative_029",
        "question": "What is a binary search tree?",
        "expected": "A binary search tree is a binary tree where left child nodes are smaller and right child nodes are larger than the parent.",
        "language": "english",
    },
    {
        "id": "negative_030",
        "question": "Binary Search Tree কি?",
        "expected": "Binary Search Tree হল একটি বাইনারি ট্রি যেখানে বাম চাইল্ড ছোট এবং ডান চাইল্ড বড় হয়।",
        "language": "bangla",
    },
    {
        "id": "negative_031",
        "question": "What is a boolean data type?",
        "expected": "A boolean is a data type that has only two values: true or false.",
        "language": "english",
    },
    {
        "id": "negative_032",
        "question": "Float data type কি?",
        "expected": "Float data type হল একটি ডেটা টাইপ যা দশমিক সংখ্যা সংরক্ষণ করে।",
        "language": "bangla",
    },
    {
        "id": "negative_033",
        "question": "What is an operator in programming?",
        "expected": "An operator is a symbol that performs operations on variables and values, such as addition or comparison.",
        "language": "english",
    },
    {
        "id": "negative_034",
        "question": "Class কি?",
        "expected": "Class হল একটি ব্লুপ্রিন্ট যা অবজেক্ট তৈরির জন্য ব্যবহৃত হয়।",
        "language": "bangla",
    },
    {
        "id": "negative_035",
        "question": "What is an object in programming?",
        "expected": "An object is an instance of a class that contains data and methods.",
        "language": "english",
    },
    {
        "id": "negative_036",
        "question": "Method কি?",
        "expected": "Method হল একটি ক্লাসের ভিতরে থাকা ফাংশন যা অবজেক্টের উপর কাজ করে।",
        "language": "bangla",
    },
    {
        "id": "negative_037",
        "question": "What is inheritance in OOP?",
        "expected": "Inheritance is a mechanism where a new class inherits properties and methods from an existing class.",
        "language": "english",
    },
    {
        "id": "negative_038",
        "question": "Encapsulation কি?",
        "expected": "Encapsulation হল ডেটা এবং মেথডকে একসাথে বান্ডল করা এবং বাইরের জন্য লুকিয়ে রাখা।",
        "language": "bangla",
    },
    {
        "id": "negative_039",
        "question": "How should I train my dog to follow basic commands?",
        "expected": "No relevant information found",
        "language": "english",
    },
    {
        "id": "negative_040",
        "question": "আমি কিভাবে বিড়ালকে লিটার বক্স ব্যবহার করতে শেখাবো?",
        "expected": "কোন প্রাসঙ্গিক তথ্য পাওয়া যায়নি",
        "language": "bangla",
    },
]

        print("\n🚀 Starting BanglaRAG System Test Suite")
        print(f"📊 Running {len(test_cases)} test cases...")
        print("🌐 Testing English & Bangla queries")
        print(f"⚖️  Using {self.judge_model} for answer evaluation")
        print("📚 Evaluating textbook content comprehension")
        print("=" * 60)

        results = []

        for test_case in test_cases:
            result = self.test_single_question(
                test_case["question"],
                test_case["expected"],
                test_case["id"],
                test_case["language"],
            )
            results.append(result)
            time.sleep(1)  # Brief pause between tests

        self.test_results = results
        return results

    def generate_test_report(self, save_to_file=True):
        """Generate comprehensive test report with language-specific metrics."""
        if not self.test_results:
            print("No test results to report. Run test suite first.")
            return

        # Calculate overall statistics
        total_tests = len(self.test_results)
        passed_tests = sum(1 for r in self.test_results if r["equivalent"])
        failed_tests = total_tests - passed_tests
        pass_rate = (passed_tests / total_tests) * 100

        avg_response_time = (
            sum(r["response_time"] for r in self.test_results) / total_tests
        )

        # Calculate language-specific statistics
        english_tests = [r for r in self.test_results if r["language"] == "english"]
        bangla_tests = [r for r in self.test_results if r["language"] == "bangla"]

        english_passed = sum(1 for r in english_tests if r["equivalent"])
        bangla_passed = sum(1 for r in bangla_tests if r["equivalent"])

        english_pass_rate = (
            (english_passed / len(english_tests)) * 100 if english_tests else 0
        )
        bangla_pass_rate = (
            (bangla_passed / len(bangla_tests)) * 100 if bangla_tests else 0
        )

        # Calculate confidence distribution
        confidence_counts = {"HIGH": 0, "MEDIUM": 0, "LOW": 0}
        for result in self.test_results:
            if result["equivalent"]:
                confidence_counts[result["confidence"]] += 1

        # Generate report
        report = {
            "test_summary": {
                "timestamp": datetime.now().isoformat(),
                "total_tests": total_tests,
                "passed": passed_tests,
                "failed": failed_tests,
                "pass_rate": round(pass_rate, 2),
                "average_response_time": round(avg_response_time, 2),
                "language_breakdown": {
                    "english": {
                        "total": len(english_tests),
                        "passed": english_passed,
                        "pass_rate": round(english_pass_rate, 2),
                    },
                    "bangla": {
                        "total": len(bangla_tests),
                        "passed": bangla_passed,
                        "pass_rate": round(bangla_pass_rate, 2),
                    },
                },
                "confidence_distribution": confidence_counts,
            },
            "detailed_results": self.test_results,
        }

        # Print summary
        print("\n" + "=" * 60)
        print("📋 BANGLARAG SYSTEM TEST REPORT")
        print("=" * 60)
        print(f"📊 OVERALL RESULTS:")
        print(f"   Total Tests: {total_tests}")
        print(f"   Passed: {passed_tests}")
        print(f"   Failed: {failed_tests}")
        print(f"   Pass Rate: {pass_rate:.1f}%")
        print(f"   Avg Response Time: {avg_response_time:.2f}s")

        print(f"\n🌐 LANGUAGE-SPECIFIC RESULTS:")
        print(
            f"   English: {english_passed}/{len(english_tests)} ({english_pass_rate:.1f}%)"
        )
        print(
            f"   Bangla: {bangla_passed}/{len(bangla_tests)} ({bangla_pass_rate:.1f}%)"
        )

        print(f"\n📈 CONFIDENCE DISTRIBUTION:")
        for conf, count in confidence_counts.items():
            print(f"   {conf}: {count} tests")

        # Show failed tests
        failed_results = [r for r in self.test_results if not r["equivalent"]]
        if failed_results:
            print(f"\n❌ Failed Tests ({len(failed_results)}):")
            for result in failed_results:
                lang_flag = {"english": "🇺🇸", "bangla": "🇧🇩"}.get(
                    result["language"], "🌐"
                )
                print(f"  {lang_flag} {result['test_id']}: {result['question']}")
                print(f"    Reason: {result['explanation']}")

        # Show passed tests
        passed_results = [r for r in self.test_results if r["equivalent"]]
        if passed_results:
            print(f"\n✅ Passed Tests ({len(passed_results)}):")
            for result in passed_results:
                confidence_emoji = {"HIGH": "🟢", "MEDIUM": "🟡", "LOW": "🔴"}.get(
                    result["confidence"], "⚪"
                )
                lang_flag = {"english": "🇺🇸", "bangla": "🇧🇩"}.get(
                    result["language"], "🌐"
                )
                print(
                    f"  {lang_flag} {result['test_id']}: {result['question']} {confidence_emoji}"
                )

        # Save to file
        if save_to_file:
            filename = (
                f"banglarag_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            )
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(report, f, indent=2, ensure_ascii=False)
            print(f"\n💾 Detailed report saved to: {filename}")

        print("=" * 60)

        return report


def run_quick_test():
    """Run a quick test with a few questions."""
    print("🏃‍♂️ Running Quick RAG Test...")

    # Check if database exists
    db = load_database()
    if not db:
        print("❌ Database not found. Please run create_database.py first.")
        return

    # Check if Ollama is available
    models = get_available_models()
    if not models:
        print("❌ No Ollama models available. Please install a model: ollama pull phi3")
        return

    # Initialize tester
    tester = RAGTester(db)

    # Test a few questions
    quick_tests = [
        (
            "What is an algorithm?",
            "A procedure or set of instructions for solving a problem",
        ),
        (
            "How does quicksort work?",
            "Divides array using pivot, recursively sorts partitions",
        ),
        ("What is machine learning?", "No relevant information found"),  # Should fail
    ]

    results = []
    for question, expected in quick_tests:
        result = tester.test_single_question(question, expected)
        results.append(result)

    # Quick summary
    passed = sum(1 for r in results if r["equivalent"])
    print(f"\n📊 Quick Test Results: {passed}/{len(results)} passed")

    return results


def run_bangla_quick_test():
    """Run a quick test with mixed English and Bangla questions."""
    print("🏃‍♂️ Running Quick BanglaRAG Test...")

    # Check if database exists
    db = load_database()
    if not db:
        print("❌ Database not found. Please run create_database.py first.")
        return

    # Check if Ollama is available
    models = get_available_models()
    if not models:
        print("❌ No Ollama models available. Please install a model: ollama pull phi3")
        return

    # Initialize tester
    tester = RAGTester(db)

    # Test mixed language questions
    quick_tests = [
        (
            "What is an algorithm?",
            "A procedure or set of instructions for solving a problem",
            "english",
        ),
        (
            "অ্যালগরিদম কি?",
            "অ্যালগরিদম হল একটি সমস্যা সমাধানের জন্য নির্দিষ্ট নির্দেশাবলীর একটি ক্রম",
            "bangla",
        ),
        (
            "How does quicksort work?",
            "Divides array using pivot, recursively sorts partitions",
            "english",
        ),
        (
            "কুইকসর্টের সময় জটিলতা কত?",
            "গড় ক্ষেত্রে O(n log n), সবচেয়ে খারাপ ক্ষেত্রে O(n²)",
            "bangla",
        ),
        (
            "What is machine learning?",
            "No relevant information found",
            "english",
        ),  # Should fail
    ]

    results = []
    for question, expected, language in quick_tests:
        result = tester.test_single_question(question, expected, language=language)
        results.append(result)

    # Quick summary
    passed = sum(1 for r in results if r["equivalent"])
    english_passed = sum(
        1 for r in results if r["language"] == "english" and r["equivalent"]
    )
    bangla_passed = sum(
        1 for r in results if r["language"] == "bangla" and r["equivalent"]
    )

    print(f"\n📊 Quick Test Results:")
    print(f"   Overall: {passed}/{len(results)} passed")
    print(
        f"   English: {english_passed}/{sum(1 for r in results if r['language'] == 'english')} passed"
    )
    print(
        f"   Bangla: {bangla_passed}/{sum(1 for r in results if r['language'] == 'bangla')} passed"
    )

    return results


if __name__ == "__main__":
    # Display configuration information
    print("="*60)
    print("🧪 BanglaRAG System Testing Framework")
    print("="*60)
    print("📋 Test Configuration:")
    print(f"   🤖 Preferred Model: {PREFERRED_MODEL}")
    print(f"   🔄 Fallback Models: {FALLBACK_MODELS}")
    print(f"   ⚖️  Judge Model: {PREFERRED_MODEL} (for answer evaluation)")
    print("="*60)
    print("\nChoose test mode:")
    print("1. Quick test (5 mixed-language questions)")
    print("2. Full test suite (20+ mixed-language questions)")
    print("3. Original quick test (3 English questions)")

    choice = input("\nEnter choice (1, 2, or 3): ").strip()

    if choice == "1":
        run_bangla_quick_test()
    elif choice == "2":
        # Full test suite
        db = load_database()
        if not db:
            print("❌ Database not found. Please run create_database.py first.")
        else:
            tester = RAGTester(db)
            tester.run_test_suite()
            tester.generate_test_report()
    elif choice == "3":
        run_quick_test()
    else:
        print("Invalid choice. Running Bangla quick test...")
        run_bangla_quick_test()
