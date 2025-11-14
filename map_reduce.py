import pandas as pd

class BookRatesCounter:
    def __init__(self, maxRows, csvPaths):
        self.maxRows = maxRows
        self.csvs = []
        for path in csvPaths:
            self.csvs.append(pd.read_csv(path, chunksize=maxRows))
    
    def start(self):
        index = 1
        for csv in self.csvs:
            for chunk in csv:
                self.map(chunk, index)
                index += 1
        numShuffles = self.shuffle(index)
        self.reduce(numShuffles)

    def map(self, data, index):
        scoreCounts = dict()
        for score in data['review/score']:
            if score in scoreCounts:
                scoreCounts[score] += 1
            else: 
                scoreCounts[score] = 1
        self.writeDictIntoFile(f'map_{index}_result.txt', scoreCounts)

    def shuffle(self, numMaps):
        sortedFiles = []
        for i in range(1, numMaps):
            with open(f'map_{i}_result.txt', 'r') as file:
                line = file.readline()
                scoreCounts = dict()
                while line:
                    score, count = line.split(",")
                    scoreCounts[score] = count
                    line = file.readline().strip()
            scoreCounts = dict(sorted(scoreCounts.items()))
            self.writeDictIntoFile(f'map_{i}_result.txt', scoreCounts)
            sortedFiles.append(open(f'map_{i}_result.txt', 'r'))
        index = 1
        shuffleScoreCounts = dict()
        while True:
            minScore = ""
            for file in sortedFiles:
                curLine = file.tell()
                line = file.readline().strip()
                if line:
                    score, count = line.split(',')
                    if len(minScore) == 0 or score < minScore:
                        minScore = score
                    file.seek(curLine)
            if len(minScore) == 0:
                break
            minScoreCounts = []
            for file in sortedFiles:
                curLine = file.tell()
                line = file.readline().strip()
                if line:
                    score, count = line.split(',')
                    if score == minScore:
                        minScoreCounts.append(count)
                    else:
                        file.seek(curLine)
            shuffleScoreCounts[minScore] = ",".join(minScoreCounts)
            if len(shuffleScoreCounts) >= self.maxRows:
                self.writeDictIntoFile(f'shuffle_{index}_result.txt', shuffleScoreCounts)
                index += 1
                shuffleScoreCounts = dict()
        if len(shuffleScoreCounts) > 0:
            self.writeDictIntoFile(f'shuffle_{index}_result.txt', shuffleScoreCounts)
        return index

    def reduce(self, numShuffles):
        resultScoreCounts = dict()
        index = 1
        for i in range(1, numShuffles + 1):
            with open(f'shuffle_{i}_result.txt', 'r') as file:
                line = file.readline()
                while line:
                    splittedLine = line.split(",")
                    score = splittedLine[0]
                    resultScoreCounts[score] = sum(map(int, splittedLine[1:]))
                    if len(resultScoreCounts) >= self.maxRows:
                        self.writeDictIntoFile(f'reduce_{index}_result.txt', resultScoreCounts)
                        index += 1
                    line = file.readline().strip()
        if len(resultScoreCounts) > 0:
            sortedByCounts = dict(sorted(resultScoreCounts.items(), key=lambda item: -item[1]))
            self.writeDictIntoFile(f'reduce_{index}_result.txt', sortedByCounts)

    def writeDictIntoFile(self, fileName, dict):
        with open(fileName, 'w') as file:
            for key, value in dict.items():
                file.write(f"{key},{value}\n")

counter = BookRatesCounter(1000000, ["Books_rating.csv"])
counter.start()
